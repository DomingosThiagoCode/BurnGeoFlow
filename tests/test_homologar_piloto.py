import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from shapely.geometry import box, mapping

from burngeoflow.processamento.patches import exportar
from scripts import homologar_piloto as piloto


class Piloto(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.pasta = self.base / "homologacao_piloto"
        self.destino = self.pasta / "rodada-1.json"
        self.candidatos = piloto.carregar()
        self.ids = [c["id"] for c in self.candidatos if c["rodada"] == 1]

    def test_plano_congelado_e_exclusao_dos_oito(self):
        ids = {c["id"] for c in self.candidatos}
        self.assertEqual(len(ids), 12)
        self.assertFalse(ids & piloto.DESENVOLVIMENTO)
        for n in (1, 2, 3):
            self.assertEqual([c["estrato"] for c in self.candidatos if c["rodada"] == n],
                             ["1", "2-7", "8-30", "31+"])
        for eid in piloto.DESENVOLVIMENTO:
            with self.assertRaisesRegex(ValueError, "desenvolvimento"):
                piloto.evento(self.base, eid, True)
        outro = self.base / "alterado.json"
        outro.write_text("{}")
        with patch.object(piloto, "PLANO", outro), self.assertRaises(ValueError):
            piloto.carregar()

    def test_local_sem_credencial_nem_download_e_trava(self):
        with patch.object(piloto, "carregar_configuracao_gee") as auth, \
             patch.object(piloto, "pipeline") as pipeline, \
             patch.object(piloto, "resolver_uf_ou_brasil") as ibge:
            with self.assertRaises(FileNotFoundError):
                piloto.executar(self.base, 1, False)
            d = json.loads(self.destino.read_bytes())
            self.assertFalse(d["concluida"])
            self.assertEqual(d["interrupcao"]["etapa"], "UF:MS")
            with self.assertRaisesRegex(ValueError, "incompleta"):
                piloto.executar(self.base, 2, True)
            with self.assertRaises(FileNotFoundError):
                piloto.evento(self.base, self.ids[0], False)
            db = sqlite3.connect(self.pasta / "controle.sqlite3")
            try:
                db.execute("BEGIN IMMEDIATE")
                with self.assertRaises(sqlite3.OperationalError):
                    piloto.executar(self.base, 1, True)
            finally:
                db.close()
            auth.assert_not_called()
            pipeline.assert_not_called()
            ibge.assert_not_called()

    def preparar(self):
        limites = self.pasta / "catalogo/limites"
        limites.mkdir(parents=True)
        for nome in ("uf_ms", "brasil"):
            (limites / f"malha_ibge_2024_{nome}.json").write_text("{}")
        for j, eid in enumerate(self.ids):
            pasta = self.base / str(eid) / "patches/aquisicao_p1"
            pasta.mkdir(parents=True)
            n = min(3, j + 1)
            dados = [
                dict(type="Feature", geometry=mapping(box(-57, -17, -56.99 + i/100, -16.99)),
                     properties=dict(id_incendio=eid, rank=1, data=f"2020-01-0{i+1}"))
                for i in range(n)
            ]
            origem = pasta / f"P1_componentes_{eid}.geojson"
            origem.write_text(json.dumps(dict(type="FeatureCollection", features=dados)))
            (pasta / f"aquisicao_{eid}.json").write_text(json.dumps(dict(
                id_incendio=eid, ano_dataset=2020, datas=n, registros_fonte=n, pagina=50,
                colecao="JRC/GWIS/GlobFire/v2/DailyPerimeters/2020",
                momento_utc="2020-01-01", estrategia_gee="interativo",
                projeto_google_cloud="valor-privado",
            )))
            if j > 0:
                exportar(origem, self.base / str(eid), eid)

    def test_rodada_sintetica_retomada_sem_nova_consulta_e_alteracao(self):
        self.preparar()
        with patch.object(piloto, "homologar", return_value={"origem":"cache local"}) as cat, \
             patch.object(piloto, "conferir", return_value={"paginas": 1}), \
             patch.object(piloto, "carregar_configuracao_gee") as auth:
            original = piloto.evento
            def interromper(base, eid, remoto):
                if eid == self.ids[1]:
                    raise RuntimeError("falha simulada")
                return original(base, eid, remoto)
            with patch.object(piloto, "evento", side_effect=interromper), self.assertRaises(RuntimeError):
                piloto.executar(self.base, 1, False)
            d = json.loads(self.destino.read_bytes())
            self.assertEqual(d["cobertura"]["conferidos"], 1)
            self.assertEqual(d["interrupcao"]["etapa"], str(self.ids[1]))
            self.assertEqual(d["cobertura"]["selecionados"], 4)
            self.assertEqual(d["cobertura"]["pares_p2"], 0)
            d = piloto.executar(self.base, 1, False)
            self.assertTrue(d["concluida"])
            self.assertEqual(d["cobertura"]["conferidos"], 4)
            self.assertEqual(d["cobertura"]["pares_p2"], 5)
            self.assertTrue(all(i["verificacoes"] > 0 for i in d["resultados"]))
            self.assertNotIn("valor-privado", self.destino.read_text(encoding="utf8"))
            self.assertTrue(all(not call.args[-1] for call in cat.call_args_list))
            cat.reset_mock()
            piloto.executar(self.base, 1, True)
            auth.assert_not_called()
            cat.assert_not_called()
            eid = self.ids[0]
            p = next((self.base / str(eid)).glob("patches/*/serie.csv"))
            p.write_bytes(b"alterado")
            with self.assertRaisesRegex(ValueError, "modificada"):
                piloto.executar(self.base, 2, True)
            auth.assert_not_called()

    def test_interrupcao_antes_dos_eventos_e_adulteracao(self):
        with patch.object(piloto, "carregar_configuracao_gee"), \
             patch.object(piloto, "resolver_uf_ou_brasil", return_value={}), \
             patch.object(piloto, "homologar", side_effect=RuntimeError("quota")), \
             patch.object(piloto, "evento") as ev:
            with self.assertRaisesRegex(RuntimeError, "quota"):
                piloto.executar(self.base, 1, True)
            ev.assert_not_called()
        d = json.loads(self.destino.read_bytes())
        d["concluida"] = True
        self.destino.write_text(json.dumps(d))
        with self.assertRaisesRegex(ValueError, "integridade"):
            piloto.executar(self.base, 1, False)
