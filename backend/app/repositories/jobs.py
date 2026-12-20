"""Persistência operacional SQLite dos jobs, independente dos GeoJSONs.

Não armazena geometria nem modifica as tabelas científicas. O banco é novo,
reconstruível apenas quanto aos metadados de execução, não quanto ao estado de
uma tarefa em andamento. Migrações fazem backup explícito antes da alteração.
"""
from __future__ import annotations

from datetime import datetime, timezone
import psutil
from pathlib import Path
import sqlite3
from typing import Callable
from uuid import uuid4

ESTADOS_ATIVOS = ("queued", "running")
ESTADOS_FINAIS = ("completed", "failed", "interrupted")


class JobConflito(RuntimeError):
    """Tarefa duplicada ou transição inválida."""


class JobNaoEncontrado(LookupError):
    """ID de job desconhecido."""


def utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_utc(value: str) -> datetime:
    return datetime.fromisoformat(value)


def vivo(pid: int | None) -> bool:
    if not pid or pid < 1:
        return False
    try:
        processo = psutil.Process(pid)
        return processo.is_running() and processo.status() != psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:
        return False
    except psutil.AccessDenied:
        return True


class JobStore:
    def __init__(self, db: Path):
        self.db = Path(db).expanduser().resolve()
        self.db.parent.mkdir(parents=True, exist_ok=True)
        self._inicializar()

    def conexao(self) -> sqlite3.Connection:
        c = sqlite3.connect(self.db, timeout=10, isolation_level=None)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA busy_timeout=10000")
        c.execute("PRAGMA foreign_keys=ON")
        return c

    def _inicializar(self) -> None:
        with self.conexao() as c:
            c.execute("BEGIN IMMEDIATE")
            versao = c.execute("PRAGMA user_version").fetchone()[0]
            if versao > 2:
                raise RuntimeError("Schema SQLite desconhecido: atualização necessária")
            if versao == 0:
                if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='jobs'").fetchone():
                    raise RuntimeError("SQLite existente sem versão de schema: não migrar automaticamente")
                c.execute("""
                    CREATE TABLE jobs (
                      id TEXT PRIMARY KEY,
                      incendio INTEGER NOT NULL CHECK (incendio > 0),
                      origem TEXT NOT NULL CHECK (origem IN ('auto','local','gee','brutos')),
                      ano INTEGER CHECK (ano BETWEEN 2001 AND 2020),
                      status TEXT NOT NULL CHECK (status IN ('queued','running','completed','failed','interrupted')),
                      pid INTEGER, created_at TEXT NOT NULL, started_at TEXT,
                      finished_at TEXT, heartbeat_at TEXT, exit_code INTEGER, error TEXT,
                      patches INTEGER CHECK (patches IN (0,1))
                    )
                """)
            if versao == 1:
                # Snapshot consistente, inclusive WAL; o lock impede novos escritores.
                backup = self.db.with_name(self.db.stem + ".v1-" + uuid4().hex + ".sqlite3")
                origem = self.conexao()
                destino = sqlite3.connect(backup)
                try:
                    origem.backup(destino)
                finally:
                    destino.close()
                    origem.close()
                c.execute("ALTER TABLE jobs ADD COLUMN patches INTEGER CHECK (patches IN (0,1))")
                c.execute("DROP INDEX IF EXISTS ix_jobs_single_active")
                # No schema antigo queued significava worker prestes a iniciar,
                # sem persistir o modo patches. Não adivinhar.
                c.execute("""UPDATE jobs SET status='interrupted', finished_at=?,
                             error=? WHERE status='queued'""",
                          (utc(), "Tarefa antiga sem modo persistido; solicite novamente"))
            if versao < 2:
                c.execute("""CREATE UNIQUE INDEX ix_jobs_single_running
                             ON jobs ((1)) WHERE status='running'""")
                c.execute("""CREATE UNIQUE INDEX ix_jobs_active_event
                             ON jobs (incendio) WHERE status IN ('queued','running')""")
                c.execute("PRAGMA user_version=2")
            c.execute("COMMIT")
            c.execute("PRAGMA journal_mode=WAL")

    @staticmethod
    def _obj(row: sqlite3.Row | None) -> dict | None:
        return dict(row) if row is not None else None

    def criar(self, incendio: int, origem: str, ano: int | None, *, patches: bool = False) -> dict:
        identificador = uuid4().hex
        with self.conexao() as c:
            try:
                c.execute(
                    """INSERT INTO jobs
                       (id, incendio, origem, ano, status, created_at, patches)
                       VALUES (?, ?, ?, ?, 'queued', ?, ?)""",
                    (identificador, incendio, origem, ano, utc(), int(patches)),
                )
            except sqlite3.IntegrityError as exc:
                raise JobConflito(
                    "Este ID já está aguardando ou em processamento."
                ) from exc
        return self.obter(identificador)

    def obter(self, job_id: str) -> dict:
        with self.conexao() as c:
            item = self._obj(
                c.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
            )
        if item is None:
            raise JobNaoEncontrado("Execução desconhecida")
        return item

    def listar(self, limite: int = 20) -> list[dict]:
        with self.conexao() as c:
            c.execute("BEGIN")
            # O limite aplica-se apenas ao histórico, nunca à fila.
            ativos = c.execute("""SELECT * FROM jobs WHERE status IN ('running','queued')
                                  ORDER BY CASE status WHEN 'running' THEN 0 ELSE 1 END, rowid""").fetchall()
            historico = c.execute("""SELECT * FROM jobs WHERE status NOT IN ('running','queued')
                                     ORDER BY rowid DESC LIMIT ?""",
                                  (max(1, min(limite, 100)),)).fetchall()
            return [dict(r) for r in ativos + historico]

    def promover_fila_para_patches(self) -> int:
        """A fase atual é aquisição; não altera tarefas iniciadas ou históricas."""
        with self.conexao() as c:
            return c.execute("""UPDATE jobs SET patches=1
                                WHERE status='queued' AND patches IS NOT 1""").rowcount

    def rodando(self) -> dict | None:
        with self.conexao() as c:
            return self._obj(c.execute("SELECT * FROM jobs WHERE status='running'").fetchone())

    def despachar(self, lancar: Callable[[dict], int]) -> dict | None:
        """Reserva e inicia o mais antigo sob lock SQLite; worker confirma o PID."""
        with self.conexao() as c:
            c.execute("BEGIN IMMEDIATE")
            if c.execute("SELECT 1 FROM jobs WHERE status='running'").fetchone():
                return None
            job = self._obj(c.execute(
                "SELECT * FROM jobs WHERE status='queued' ORDER BY rowid LIMIT 1"
            ).fetchone())
            if job is None:
                return None
            agora = utc()
            try:
                pid = lancar(job)
            except (OSError, ValueError) as exc:
                c.execute("""UPDATE jobs SET status='failed', exit_code=1,
                             finished_at=?, error=? WHERE id=?""",
                          (agora, f"Não foi possível iniciar worker: {type(exc).__name__}", job["id"]))
            else:
                c.execute("""UPDATE jobs SET status='running', pid=?, started_at=?,
                             heartbeat_at=? WHERE id=?""", (pid, agora, agora, job["id"]))
            return dict(c.execute("SELECT * FROM jobs WHERE id=?", (job["id"],)).fetchone())

    def iniciar(self, job_id: str, pid: int) -> None:
        with self.conexao() as c:
            c.execute("BEGIN IMMEDIATE")
            cursor = c.execute("""UPDATE jobs SET heartbeat_at=?
                                  WHERE id=? AND status='running' AND pid=?""",
                               (utc(), job_id, pid))
            if cursor.rowcount == 1:
                return
            cursor = c.execute(
                """UPDATE jobs SET status='running', pid=?, started_at=?, heartbeat_at=?
                   WHERE id=? AND status='queued'
                   AND NOT EXISTS (SELECT 1 FROM jobs WHERE status='running')
                   AND rowid=(SELECT rowid FROM jobs WHERE status='queued' ORDER BY rowid LIMIT 1)""",
                (pid, utc(), utc(), job_id),
            )
            if cursor.rowcount != 1:
                raise JobConflito("Tarefa não é a próxima da fila ou já possui outro worker")

    def heartbeat(self, job_id: str) -> None:
        with self.conexao() as c:
            c.execute(
                """UPDATE jobs SET heartbeat_at=?
                   WHERE id=? AND status='running'""",
                (utc(), job_id),
            )

    def finalizar(
        self, job_id: str, exit_code: int,
        erro: str | None = None,
    ) -> None:
        estado = "completed" if exit_code == 0 else "failed"
        with self.conexao() as c:
            cursor = c.execute(
                """UPDATE jobs SET status=?, exit_code=?, error=?,
                   heartbeat_at=?, finished_at=?
                   WHERE id=? AND status IN ('queued','running')""",
                (estado, exit_code, erro, utc(), utc(), job_id),
            )
            if cursor.rowcount != 1:
                raise JobConflito("Tarefa já finalizada")

    def interromper(self, job_id: str, estado: str, pid: int | None) -> dict:
        with self.conexao() as c:
            c.execute("""UPDATE jobs SET status='interrupted', error=?, finished_at=?
                         WHERE id=? AND status=? AND pid IS ?""",
                      ("Interrompido pelo operador", utc(), job_id, estado, pid))
        return self.obter(job_id)

    def reconciliar(self, job: dict, *, timeout_s: float = 120) -> dict:
        if job["status"] != "running":
            return job
        base = job["heartbeat_at"] or job["created_at"]
        if (datetime.now(timezone.utc) - parse_utc(base)).total_seconds() < timeout_s:
            return job
        if vivo(job["pid"]):
            return job
        with self.conexao() as c:
            c.execute(
                """UPDATE jobs SET status='interrupted', error=?,
                   finished_at=?
                   WHERE id=? AND status='running'
                   AND heartbeat_at IS ?""",
                ("Processo não atualiza estado e não está ativo", utc(),
                 job["id"], job["heartbeat_at"]),
            )
        return self.obter(job["id"])
