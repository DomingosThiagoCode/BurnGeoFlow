"""Testes da fila com SQLite e subprocessos reais, sem GEE."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
from time import monotonic, sleep
import json
import shutil
import sqlite3
import unittest
from unittest.mock import patch

from backend.app.repositories.jobs import JobStore
from backend.app.services.job_service import JobService

CLI = """
import argparse, json, os, time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--id', type=int)
p.add_argument('--origem')
p.add_argument('--ano')
p.add_argument('--saida')
p.add_argument('--patches', action='store_true')
a=p.parse_args()
base=Path(a.saida).parent
lock=base/'exclusao'
fd=os.open(lock, os.O_CREAT|os.O_EXCL|os.O_WRONLY)
os.close(fd)
try:
    with (base/'ordem.jsonl').open('a', encoding='utf-8') as f:
        f.write(json.dumps(vars(a))+'\\n')
    time.sleep(.25)
finally:
    lock.unlink()
raise SystemExit(7 if a.id==101 else 0)
"""


class TestFila(unittest.TestCase):
    def test_migracao_v1_com_backup(self):
        with TemporaryDirectory() as temp:
            db = Path(temp) / "jobs.sqlite3"
            with sqlite3.connect(db) as c:
                c.executescript("""
                    CREATE TABLE jobs (
                        id TEXT PRIMARY KEY, incendio INTEGER NOT NULL,
                        origem TEXT NOT NULL, ano INTEGER, status TEXT NOT NULL,
                        pid INTEGER, created_at TEXT NOT NULL, started_at TEXT,
                        finished_at TEXT, heartbeat_at TEXT, exit_code INTEGER, error TEXT
                    );
                    CREATE UNIQUE INDEX ix_jobs_single_active ON jobs ((1))
                    WHERE status IN ('queued','running');
                    INSERT INTO jobs (id,incendio,origem,status,created_at)
                    VALUES ('old-completed',1,'local','completed','2020-01-01T00:00:00+00:00'),
                           ('old-queued',2,'local','queued','2020-01-01T00:00:00+00:00');
                    PRAGMA user_version=1;
                """)
            s = JobStore(db)
            self.assertEqual(s.obter("old-completed")["status"], "completed")
            self.assertEqual(s.obter("old-queued")["status"], "interrupted")
            self.assertIsNone(s.obter("old-completed")["patches"])
            backups = list(db.parent.glob("jobs.v1-*.sqlite3"))
            self.assertEqual(len(backups), 1)
            with sqlite3.connect(backups[0]) as c:
                self.assertEqual(c.execute("PRAGMA user_version").fetchone()[0], 1)
                self.assertEqual(c.execute("SELECT status FROM jobs WHERE id='old-queued'").fetchone()[0], "queued")
            s.criar(2, "auto", 2020, patches=True)
            s.criar(3, "auto", 2020)
            JobStore(db)
            self.assertEqual(len(list(db.parent.glob("jobs.v1-*.sqlite3"))), 1)

    def test_promover_apenas_pendentes(self):
        with TemporaryDirectory() as temp:
            s = JobStore(Path(temp) / "jobs.sqlite3")
            concluido = s.criar(1, "local", None, patches=False)
            s.iniciar(concluido["id"], 12345)
            s.finalizar(concluido["id"], 0)
            ativo = s.criar(2, "local", None, patches=False)
            s.iniciar(ativo["id"], 12345)
            pendente = s.criar(3, "auto", 2020, patches=False)
            atual = s.criar(4, "auto", 2019, patches=True)
            self.assertEqual(s.promover_fila_para_patches(), 1)
            self.assertEqual(s.promover_fila_para_patches(), 0)
            self.assertEqual(s.obter(concluido["id"])["patches"], 0)
            self.assertEqual(s.obter(ativo["id"])["patches"], 0)
            self.assertEqual(s.obter(pendente["id"])["patches"], 1)
            self.assertEqual(s.obter(atual["id"])["patches"], 1)
            self.assertEqual(s.obter(pendente["id"])["ano"], 2020)

    def test_despacho_concorrente_fifo_e_fila_longa(self):
        with TemporaryDirectory() as temp:
            s = JobStore(Path(temp) / "jobs.sqlite3")
            jobs = [s.criar(i+1, "auto", 2020, patches=i%2==0) for i in range(30)]
            lancados = []
            def lancar(j):
                lancados.append(j["id"])
                return 12345
            def despachar(_):
                JobStore(s.db).despachar(lancar)
            with ThreadPoolExecutor(max_workers=8) as pool:
                list(pool.map(despachar, range(16)))
            self.assertEqual(lancados, [jobs[0]["id"]])
            self.assertEqual([j["id"] for j in s.listar(limite=1)], [j["id"] for j in jobs])
            s.finalizar(jobs[0]["id"], 1)
            s.interromper(jobs[1]["id"], "queued", None)
            s.despachar(lancar)
            self.assertEqual(lancados, [jobs[0]["id"], jobs[2]["id"]])
            self.assertEqual(s.rodando()["id"], jobs[2]["id"])

    def test_falha_ao_lancar_nao_prende_a_fila(self):
        with TemporaryDirectory() as temp:
            s = JobStore(Path(temp) / "jobs.sqlite3")
            a, b = (s.criar(i, "auto", None) for i in (1, 2))
            def falhar(_):
                raise OSError("teste")
            s.despachar(falhar)
            self.assertEqual(s.obter(a["id"])["status"], "failed")
            s.despachar(lambda _: 12345)
            self.assertEqual(s.rodando()["id"], b["id"])

    def test_workers_reais_avancam_sem_browser_e_apos_reabrir(self):
        with TemporaryDirectory() as temp:
            raiz = Path(temp)
            base = raiz / "execucoes"
            base.mkdir()
            backend = Path(__file__).resolve().parents[1]
            shutil.copytree(backend, raiz / "backend", ignore=shutil.ignore_patterns("__pycache__"))
            (raiz / "executar_pipeline.py").write_text(CLI, encoding="utf-8")
            anterior = JobService(base)
            a = anterior.store.criar(101, "local", None, patches=True)
            b = anterior.store.criar(102, "gee", 2020, patches=False)
            c = anterior.store.criar(103, "auto", 2019, patches=True)
            d = anterior.store.criar(104, "local", None)
            anterior.interromper(d["id"])
            serv = JobService(base)
            parar = Event()
            with patch("backend.app.services.job_service.ROOT", raiz):
                t = Thread(target=serv.executar_fila, args=(parar, .05), daemon=True)
                t.start()
                try:
                    limite = monotonic() + 20
                    while monotonic() < limite and serv.store.obter(c["id"])["status"] not in ("completed", "failed"):
                        sleep(.05)
                    self.assertEqual(serv.store.obter(a["id"])["exit_code"], 7)
                    self.assertEqual(serv.store.obter(b["id"])["status"], "completed")
                    self.assertEqual(serv.store.obter(c["id"])["status"], "completed")
                    self.assertEqual(serv.store.obter(d["id"])["status"], "interrupted")
                finally:
                    parar.set()
                    t.join(timeout=12)
            ordem = [json.loads(x) for x in (base / "ordem.jsonl").read_text().splitlines()]
            self.assertEqual([x["id"] for x in ordem], [101, 102, 103])
            self.assertEqual([x["patches"] for x in ordem], [True, False, True])
            self.assertEqual([x["ano"] for x in ordem], [None, "2020", "2019"])
            self.assertLessEqual(serv.store.obter(a["id"])["finished_at"], serv.store.obter(b["id"])["started_at"])
            self.assertLessEqual(serv.store.obter(b["id"])["finished_at"], serv.store.obter(c["id"])["started_at"])


if __name__ == "__main__":
    unittest.main()
