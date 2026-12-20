"""Contratos para jobs SQLite e execução local sem chamar GEE."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch
import unittest

from fastapi.testclient import TestClient

from backend.app.main import criar_app
from backend.app.repositories.jobs import JobConflito, JobStore
from backend.app.services.job_service import JobService
from backend.app.jobs.worker import trabalhar


class TestJobsStore(unittest.TestCase):
    def test_uma_execucao_ativa_por_vez_e_reabertura(self):
        with TemporaryDirectory() as temp:
            banco = Path(temp) / "jobs.sqlite3"
            s = JobStore(banco)
            j = s.criar(24340828, "local", 2020)
            self.assertEqual(j["status"], "queued")
            proximo = s.criar(24340829, "gee", 2020, patches=True)
            with self.assertRaises(JobConflito):
                s.criar(24340828, "gee", None)
            with self.assertRaises(JobConflito):
                s.iniciar(proximo["id"], 12346)
            s.iniciar(j["id"], 12345)
            self.assertEqual(s.obter(j["id"])["status"], "running")
            s.heartbeat(j["id"])
            s.finalizar(j["id"], 0)
            self.assertEqual(s.obter(j["id"])["exit_code"], 0)
            self.assertEqual(s.obter(j["id"])["status"], "completed")
            with self.assertRaises(JobConflito):
                s.finalizar(j["id"], 0)
            s = JobStore(banco)
            self.assertEqual(s.obter(proximo["id"])["patches"], 1)
            s.iniciar(proximo["id"], 12346)
            self.assertEqual(s.obter(proximo["id"])["status"], "running")

    def test_schema_nao_migra_silenciosamente(self):
        with TemporaryDirectory() as temp:
            banco = Path(temp) / "db.sqlite3"
            s = JobStore(banco)
            with s.conexao() as c:
                c.execute("PRAGMA user_version=99")
            with self.assertRaisesRegex(RuntimeError, "desconhecido"):
                JobStore(banco)

    def test_reconciliacao_so_depois_timeout_e_pid_inexistente(self):
        with TemporaryDirectory() as temp:
            s = JobStore(Path(temp) / "db.sqlite3")
            j = s.criar(24340828, "auto", None)
            self.assertEqual(s.reconciliar(j, timeout_s=120)["status"], "queued")
            j["created_at"] = (datetime.now(timezone.utc) -
                timedelta(minutes=5)).isoformat()
            with s.conexao() as c:
                c.execute("UPDATE jobs SET created_at=? WHERE id=?",
                          (j["created_at"], j["id"]))
            with patch("backend.app.repositories.jobs.vivo", return_value=False):
                result = s.reconciliar(s.obter(j["id"]), timeout_s=120)
            self.assertEqual(result["status"], "queued")
            s.iniciar(j["id"], 12345)
            with s.conexao() as c:
                c.execute("UPDATE jobs SET heartbeat_at=? WHERE id=?", (j["created_at"], j["id"]))
            with patch("backend.app.repositories.jobs.vivo", return_value=False):
                result = s.reconciliar(s.obter(j["id"]), timeout_s=120)
            self.assertEqual(result["status"], "interrupted")


class TestJobsAPI(unittest.TestCase):
    def test_criar_listar_log_e_concorrencia(self):
        with TemporaryDirectory() as temp, patch(
            "backend.app.services.job_service.subprocess.Popen"
        ) as popen:
            popen.return_value = MagicMock(pid=123456)
            base = Path(temp)
            with TestClient(criar_app(dados_dir=base)) as client:
                post = client.post("/api/jobs", json={
                    "id_incendio": 24340828,
                    "origem": "local",
                }, headers={"Origin":"http://localhost:5173"})
                self.assertEqual(post.status_code, 202, post.text)
                job = post.json()
                self.assertEqual(job["status"], "running")
                self.assertEqual(job["incendio"], 24340828)
                self.assertTrue(job["patches"])
                self.assertEqual(client.post("/api/jobs", json={
                    "id_incendio": 24340999, "patches": False,
                }).status_code, 400)
                self.assertEqual(len(client.get("/api/jobs").json()), 1)
                self.assertEqual(client.get("/api/jobs").json()[0]["id"], job["id"])
                self.assertEqual(client.get("/api/jobs/"+job["id"]).status_code, 200)
                self.assertEqual(client.get("/api/jobs/"+job["id"]+"/logs").json()["lines"], [])
                concorrente = client.post("/api/jobs", json={
                    "id_incendio": 24340829, "origem": "gee",
                })
                self.assertEqual(concorrente.status_code, 202)
                self.assertEqual(concorrente.json()["status"], "queued")
                self.assertEqual(client.post("/api/jobs", json={
                    "id_incendio":24340829, "origem":"auto",
                }).status_code, 409)
                self.assertEqual(popen.call_count, 1)
                self.assertEqual(
                    client.post("/api/jobs", json={
                        "id_incendio": 24340829, "origem": "gee",
                    }, headers={"Origin":"http://evil.example"}).status_code,
                    403,
                )
                self.assertEqual(
                    client.post("/api/jobs", json={
                        "id_incendio": -1, "origem": "gee",
                    }).status_code, 422
                )
                self.assertEqual(
                    client.post("/api/jobs", json={
                        "id_incendio": 24340828, "origem": "local", "ano":2020
                    }).status_code, 422
                )
                self.assertEqual(client.get("/api/jobs/invalid").status_code, 404)
                self.assertTrue(popen.called)
                args=popen.call_args.args[0]
                self.assertEqual(args[0], __import__("sys").executable)
                self.assertIn("--patches", args)
                self.assertNotIn("shell", popen.call_args.kwargs)

    def test_patches_curtos_worker_real_e_download(self):
        from io import BytesIO
        from time import monotonic, sleep
        from zipfile import ZipFile

        with TemporaryDirectory() as temp:
            base = Path(temp)
            ids = [(901, 1), (902, 2)]
            for id_, n in ids:
                pasta = base / str(id_) / "dados" / f"estudo_caso_{id_}"
                pasta.mkdir(parents=True)
                features = []
                for i in range(n):
                    x = -55.99 + .01 * i
                    features.append({
                        "type": "Feature",
                        "geometry": {"type": "Polygon", "coordinates": [[
                            [-56, -17], [x, -17], [x, -16.99], [-56, -16.99], [-56, -17],
                        ]]},
                        "properties": {"data": f"2020-01-0{1+2*i}", "rank": 1,
                                       "id_incendio": id_},
                    })
                (pasta / f"P1_componentes_{id_}.geojson").write_text(
                    json.dumps({"type": "FeatureCollection", "features": features}),
                    encoding="utf8",
                )

            app = criar_app(dados_dir=base)
            with TestClient(app) as client:
                pedidos = [client.post("/api/jobs", json={"id_incendio": id_, "origem": "local"})
                           for id_, _ in ids]
                for pedido in pedidos:
                    self.assertEqual(pedido.status_code, 202, pedido.text)
                jobs = [pedido.json()["id"] for pedido in pedidos]
                banco = app.state.job_service.store
                limite = monotonic() + 45
                while monotonic() < limite:
                    if all(banco.obter(j)["status"] in ("completed", "failed", "interrupted")
                           for j in jobs):
                        break
                    sleep(.1)
                lista = {j["id"]: j for j in client.get("/api/jobs").json()}
                for j, (_, n) in zip(jobs, ids):
                    logs = client.get(f"/api/jobs/{j}/logs").json()["lines"]
                    self.assertEqual(lista[j]["status"], "completed", "\n".join(logs))
                    self.assertTrue(lista[j]["zip_disponivel"])
                    self.assertFalse(any("[EXEC] tr_igt" in linha for linha in logs))
                    resposta = client.get(f"/api/jobs/{j}/patches.zip")
                    self.assertEqual(resposta.status_code, 200)
                    with ZipFile(BytesIO(resposta.content)) as z:
                        self.assertIsNone(z.testzip())
                        manifesto = json.loads(z.read("manifesto.json"))
                        self.assertEqual(manifesto["datas_p2"], n)
                        self.assertEqual(manifesto["transicoes_p2"], n-1)

    def test_lifespan_avanca_sem_consulta_http(self):
        from time import monotonic, sleep
        with TemporaryDirectory() as temp, patch(
            "backend.app.services.job_service.subprocess.Popen"
        ) as popen:
            popen.return_value = MagicMock(pid=123456)
            app = criar_app(dados_dir=Path(temp))
            with TestClient(app) as client:
                a = client.post("/api/jobs", json={"id_incendio":101, "origem":"local"}).json()
                b = client.post("/api/jobs", json={"id_incendio":102, "origem":"auto", "ano":2020, "patches":True}).json()
                self.assertEqual(b["status"], "queued")
                banco = app.state.job_service.store
                banco.finalizar(a["id"], 1)
                limite = monotonic() + 6
                while monotonic() < limite and banco.obter(b["id"])["status"] == "queued":
                    sleep(.05)
                self.assertEqual(banco.obter(b["id"])["status"], "running")
                self.assertIn("--patches", popen.call_args.args[0])
                self.assertEqual(popen.call_count, 2)

    def test_interromper_job_na_fila(self):
        with TemporaryDirectory() as temp, patch("backend.app.services.job_service.subprocess.Popen") as popen:
            popen.return_value = MagicMock(pid=123456)
            with TestClient(criar_app(dados_dir=Path(temp))) as client:
                client.post("/api/jobs", json={"id_incendio":24340829,"origem":"local"})
                j = client.post("/api/jobs", json={"id_incendio":24340828,"origem":"local"}).json()
                url = "/api/jobs/"+j["id"]+"/interromper"
                self.assertEqual(client.post(url, headers={"Origin":"https://evil.example"}).status_code,403)
                self.assertEqual(client.post(url).json()["status"],"interrupted")
                self.assertEqual(client.post(url).json()["status"],"interrupted")
                self.assertEqual(client.post("/api/jobs",json={"id_incendio":24340828,"origem":"local"}).status_code,202)

    def test_interromper_worker_desaparecido_libera_fila(self):
        import psutil
        with TemporaryDirectory() as temp:
            service = JobService(Path(temp))
            j = service.store.criar(24194371, "auto", None)
            service.store.iniciar(j["id"], 999999)
            with patch("backend.app.services.job_service.psutil.Process",
                       side_effect=psutil.NoSuchProcess(999999)), patch.object(service, "_orfaos", return_value=[]):
                self.assertEqual(service.interromper(j["id"])["status"], "interrupted")
                self.assertEqual(service.store.criar(24194371, "local", None)["status"], "queued")

    def test_reconciliar_worker_antigo_sem_descendentes(self):
        import psutil
        with TemporaryDirectory() as temp:
            service = JobService(Path(temp))
            j = service.store.criar(24194371, "auto", None)
            service.store.iniciar(j["id"], 999999)
            with service.store.conexao() as c:
                c.execute("UPDATE jobs SET heartbeat_at=? WHERE id=?",
                          ((datetime.now(timezone.utc)-timedelta(minutes=10)).isoformat(),j["id"]))
            with patch("backend.app.services.job_service.psutil.Process",
                       side_effect=psutil.NoSuchProcess(999999)), patch.object(service, "_orfaos", return_value=[]):
                self.assertEqual(service.obter(j["id"])["status"], "interrupted")

    def test_worker_termina_e_loga_sem_gge(self):
        with TemporaryDirectory() as temp:
            base = Path(temp)
            s = JobStore(base / ".burngeoflow" / "jobs.sqlite3")
            job = s.criar(24340828, "local", None)
            with patch("backend.app.jobs.worker.subprocess.Popen") as popen:
                popen.return_value.wait.return_value=0
                codigo = trabalhar(s.db, base, job["id"])
            self.assertEqual(codigo, 0)
            novo = JobStore(s.db).obter(job["id"])
            self.assertEqual(novo["status"], "completed")
            self.assertIsNotNone(novo["started_at"])
            self.assertIsNotNone(novo["finished_at"])
            texto = (base / ".burngeoflow" / "logs" /
                     (job["id"]+".log")).read_text(encoding="utf-8")
            self.assertIn("Encerrado: código 0", texto)
            self.assertIn("--origem", popen.call_args.args[0])
            self.assertIn("--saida", popen.call_args.args[0])
            self.assertNotIn("shell", popen.call_args.kwargs)

    def test_log_paginado_nao_acessa_arquivos_externos(self):
        with TemporaryDirectory() as temp:
            service = JobService(Path(temp))
            job = service.store.criar(24340828, "local", None)
            log = service.work / "logs" / (job["id"]+".log")
            log.parent.mkdir(parents=True)
            log.write_text("\n".join(f"linha {i}" for i in range(500)),
                           encoding="utf-8")
            linhas=service.log(job["id"], limite=15)
            self.assertEqual(len(linhas["lines"]),15)
            self.assertTrue(linhas["truncated"])
            with self.assertRaises(ValueError):
                service.log("../../etc/passwd")


if __name__ == "__main__":
    unittest.main()
