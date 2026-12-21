import json
from datetime import date, timedelta
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from shapely.geometry import box, mapping
from burngeoflow.aquisicao import earth_engine as gee
from test_exportacao_batch import fake_gee, dados_fake
from scripts import confirmar_e5 as e


def inventario():
    return [dict(ano=2020, id=87000000+j, datas_distintas=n, registros_na_aoi=n,
                 primeira_data="2020-01-01", ultima_data=f"2020-01-{n}")
            for j, n in enumerate([25]*10+[31]*6)]


class Confirmacao(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.rel = self.base / "confirmacao_e5" / "confirmacao.json"
        self.candidatos = e.selecionar(inventario())
        self.ids = [r["id"] for r in self.candidatos]

    def rodar(self, **opcoes):
        with patch.object(e, "amostra", return_value=self.candidatos):
            return e.executar(self.base, self.base / "catalogo.json", **opcoes)

    def test_amostra_registrada_sem_aquisicao(self):
        with patch.object(e.piloto, "medir") as medir:
            casos = e.amostra()
            ids = {r["id"] for r in casos}
            self.assertEqual(len(ids), 16)
            self.assertFalse(ids & (e.DESENVOLVIMENTO | {c["id"] for c in e.piloto.carregar()}))
            self.assertEqual(sum(r["datas_aoi"] for r in casos), 501)
            self.assertEqual(sum(r["registros_aoi"] for r in casos), 5556)
            self.assertEqual(sum(r["estrato"] == "31+" for r in casos), 6)
            original = [dict(id=r["id"], ano=r["ano"], datas_distintas=r["datas_aoi"],
                             registros_na_aoi=r["registros_aoi"], primeira_data=r["inicio_aoi"],
                             ultima_data=r["fim_aoi"]) for r in reversed(casos)]
            with patch.object(e, "inventario", return_value=original):
                self.assertEqual(e.amostra(Path("catalogo.json")), casos)
                original[0]["registros_na_aoi"] += 1
                with self.assertRaisesRegex(ValueError, "diverge"):
                    e.amostra(Path("catalogo.json"))
            with patch.object(e, "DIGEST", "alterado"), self.assertRaisesRegex(ValueError, "alterado"):
                e.amostra()
            medir.assert_not_called()

    def test_tamanho_exclusoes_ordem_e_origem(self):
        r = inventario()
        r[0]["datas_distintas"] = 31
        amostra = e.selecionar(r)
        self.assertEqual(amostra, e.selecionar(list(reversed(r))))
        self.assertEqual(sum(i["estrato"] == "31+" for i in amostra), 7)
        self.assertEqual([i["rodada"] for i in amostra], [1]*4+[2]*4+[3]*4+[4]*4)
        r[0]["datas_distintas"] = 24
        with self.assertRaises(ValueError):
            e.selecionar(r)
        r[0]["datas_distintas"] = 25
        for eid in (24340828, 24194371, e.piloto.carregar()[0]["id"], r[1]["id"]):
            r[0]["id"] = eid
            with self.assertRaises(ValueError):
                e.selecionar(r)
        falso = self.base / "cache.json"
        falso.write_text("{}")
        with self.assertRaises(ValueError):
            e.inventario(falso)

    def test_congelamento_trava_sequencia_e_alteracoes(self):
        with patch.object(e.piloto, "medir") as medir:
            for args in (dict(lote=1, consultar=True), dict(congelar=True, consultar=True),
                         dict(lote=5), dict(lote=0), dict(congelar=True, lote=1)):
                with self.assertRaises(ValueError):
                    self.rodar(**args)
            anterior = self.base / str(self.ids[1]) / "patches"
            anterior.mkdir(parents=True)
            with self.assertRaisesRegex(ValueError, "independência"):
                self.rodar(congelar=True)
            anterior.rmdir()
            d = self.rodar(congelar=True)
            self.assertEqual(d["resumo"]["pendentes"], self.ids)
            with self.assertRaisesRegex(ValueError, "já foi"):
                self.rodar(congelar=True)
            with self.assertRaisesRegex(ValueError, "anterior"):
                self.rodar(lote=2, consultar=True)
            db = sqlite3.connect(self.base / "homologacao_piloto/controle.sqlite3")
            try:
                db.execute("BEGIN IMMEDIATE")
                with self.assertRaises(sqlite3.OperationalError):
                    self.rodar(lote=1)
            finally:
                db.close()
            with patch.object(e, "ambiente", return_value={}), self.assertRaisesRegex(ValueError, "Ambiente"):
                self.rodar(lote=1)
            with patch.object(e, "extras", return_value={}), self.assertRaisesRegex(ValueError, "Manifesto"):
                self.rodar(lote=1)
            d["manifesto"]["candidatos"].reverse()
            d["sha256_manifesto"] = e.digest(d["manifesto"])
            e.salvar(self.rel, d)
            with self.assertRaisesRegex(ValueError, "Manifesto"):
                self.rodar(lote=1)
            self.rel.write_text("{}")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                self.rodar(lote=1)
            medir.assert_not_called()

    def test_sinal_da_mediana_e_influencia(self):
        def resultado(deltas):
            linhas = [dict(id=i, comparacao_blocos=None if v is None else
                           {"mae": dict(com_tr=1+v, p1_representatividade=1)})
                      for i, v in enumerate(deltas)]
            return e.interpretar(e.efeito_por_evento(linhas))
        for v in ([], [None], [-0.2], [-0.5, 0.1], [-0.8, -0.1, 0.3], [0, 0]):
            self.assertEqual(resultado(v), "inconclusivo")
        self.assertEqual(resultado([-0.2, None, -0.1]), "vantagem_descritiva_consistente")
        self.assertEqual(resultado([0.3, 0.2, -0.1]), "piora_descritiva_consistente")

    def preparar_geometrias(self, eid, estatico=False):
        # Apenas as respostas remotas são simuladas. As páginas, os polígonos,
        # a seleção P2, os indicadores e os ZIPs percorrem o código operacional.
        pasta = self.base / str(eid) / "patches/aquisicao_p1"
        pasta.mkdir(parents=True)
        n = next(c["datas_aoi"] for c in self.candidatos if c["id"] == eid)
        ee, _ = fake_gee()
        fc, _ = dados_fake(eid)
        props = fc["features"][0]["properties"]
        fc["features"] = []
        for j in range(n):
            k = 0 if estatico else j * (1 + eid % 7)
            dia = (date(2020, 1, 1) + timedelta(days=j)).isoformat()
            fc["features"].append(dict(type="Feature",
                geometry=mapping(box(-57, -17, -56.99+k/10000, -16.99)),
                properties={**props, "data": dia}))
        ee.data.computeFeatures = Mock(return_value=json.loads(json.dumps(fc)))
        with patch.object(gee, "localizar_evento", return_value=("evento", 2020, n)), \
             patch.object(gee, "construir_produtos", return_value=("p1", None, n)):
            gee.adquirir(eid, pasta, ano=2020, projeto="segredo-teste",
                        ee_modulo=ee, somente_p1=True, informar=lambda _: None)
        ee.batch.Export.table.toAsset.assert_called_once()

    def test_quatro_lotes_sinteticos_retomada_e_relatorio_unico(self):
        self.rodar(congelar=True)
        primeiro = self.ids[0]
        self.preparar_geometrias(primeiro)
        with patch.object(gee, "inicializar", side_effect=AssertionError("acesso remoto")):
            with self.assertRaises(FileNotFoundError):
                self.rodar(lote=1)
        d = e.ler(self.rel)
        self.assertEqual(d["interrupcao"]["id"], self.ids[1])
        self.assertEqual(d["resumo"]["conclusao"], "pendente")
        self.assertNotIn("primario", d["resumo"])
        item = d["resultados"][0]
        self.assertEqual(item["balanco_p2"]["pares"], self.candidatos[0]["datas_aoi"] - 1)
        self.assertGreater(item["balanco_p2"]["nova_km2"], 0)
        self.assertAlmostEqual(item["balanco_p2"]["incorporada_km2"], 0)
        self.assertEqual(d["resumo"]["totais"]["eventos_com_blocos"], 1)
        with self.assertRaisesRegex(ValueError, "retomar"):
            self.rodar(lote=1, consultar=True)
        raiz = self.base / str(primeiro) / "patches"
        serie = raiz / item["publicacao"] / "serie.csv"
        conteudo = serie.read_bytes()
        serie.write_bytes(b"modificado")
        with self.assertRaisesRegex(ValueError, "alterada"):
            self.rodar(lote=1, retomar=True, consultar=True)
        serie.write_bytes(conteudo)

        for eid in self.ids[1:]:
            self.preparar_geometrias(eid, estatico=eid == self.ids[-1])
        with patch.object(e.piloto, "medir", wraps=e.piloto.medir) as medir, \
             patch.object(gee, "inicializar", side_effect=AssertionError("acesso remoto")):
            for n in range(1, 5):
                d = self.rodar(lote=n, retomar=n == 1)
                self.assertEqual(d["resumo"]["lotes_concluidos"], n)
                self.assertEqual("primario" in d["resumo"], n == 4)
                self.rodar(lote=n, consultar=True)
                self.assertEqual([c.args[1] for c in medir.call_args_list], self.ids[1:4*n])
                self.assertFalse(any(c.args[2] for c in medir.call_args_list))
        self.assertNotIn("segredo-teste", self.rel.read_text(encoding="utf8"))
        self.assertEqual(len(d["historico"]), 1)
        self.assertEqual(d["resumo"]["primario"]["eventos_avaliados"], 15)
        self.assertEqual(d["resumo"]["primario"]["sem_blocos"], [self.ids[-1]])
        self.assertEqual(d["resumo"]["por_estrato"]["31+"]["conferidos"], 6)
        self.assertEqual(e.conferir(self.rel, self.candidatos), d)
        d["resumo"]["conclusao"] = "indevida"
        e.piloto.gravar(self.rel, {**d, "sha256_relatorio": e.digest(d)})
        with self.assertRaisesRegex(ValueError, "síntese"):
            e.conferir(self.rel, self.candidatos)

    def test_bloqueios_na_publicacao_e_no_estado_entre_dois_lotes(self):
        from scripts import confirmar_e5_local as local

        self.rodar(congelar=True)
        for eid in self.ids[:3]:
            self.preparar_geometrias(eid)
        terceiro = self.ids[2]
        pasta = self.base / str(terceiro) / "patches"
        temporario = TemporaryDirectory()
        self.addCleanup(temporario.cleanup)
        raiz_local = Path(temporario.name).resolve() / "base com espaços"
        rename, replace = Path.rename, Path.replace

        def bloquear_publicacao(path, alvo):
            if path.parent == pasta and path.name.startswith("tmp") and len(alvo.name) == 32:
                raise PermissionError("Acesso negado na publicação")
            return rename(path, alvo)

        def bloquear_estado(path, alvo):
            if (pasta in alvo.parents and alvo.name == "estado.json"
                    and json.loads(path.read_bytes()).get("indice") == 11):
                raise PermissionError("Acesso negado no checkpoint")
            return replace(path, alvo)

        with patch.object(Path, "rename", bloquear_publicacao), self.assertRaises(RuntimeError):
            self.rodar(lote=1)
        with patch.object(Path, "replace", bloquear_estado), self.assertRaises(RuntimeError):
            self.rodar(lote=1, retomar=True)
        parcial = list(pasta.glob(f"*/BurnGeoFlow_{terceiro}.zip"))
        self.assertEqual(len(parcial), 1)
        self.assertFalse((parcial[0].parent / "indicadores-retro-3/indicadores.json").exists())
        antes = e.ler(self.rel)
        self.assertEqual(antes["interrupcao"]["id"], terceiro)
        self.assertEqual(len(antes["resultados"]), 2)
        self.assertEqual(len(antes["historico"]), 1)
        adquirir = gee.adquirir

        def simular(eid, destino, **opcoes):
            self.assertEqual(eid, self.ids[3])
            self.assertEqual(destino, raiz_local / str(eid) / "patches/aquisicao_p1")
            with patch.object(gee, "adquirir", adquirir), patch.object(self, "base", raiz_local):
                self.preparar_geometrias(eid)
            return destino / f"P1_componentes_{eid}.geojson", None, {}

        with patch.object(e, "amostra", return_value=self.candidatos), \
             patch.object(gee, "inicializar", side_effect=AssertionError("GEE real")), \
             patch.object(gee, "adquirir", side_effect=simular) as remoto:
            with self.assertRaises(ValueError):
                local.executar(self.base, raiz_local, 1, consultar=True)
            with self.assertRaises(ValueError):
                local.executar(self.base, raiz_local, 2, True, True)
            self.assertFalse(raiz_local.exists())
            p1 = pasta / "aquisicao_p1" / f"P1_componentes_{terceiro}.geojson"
            original = p1.read_bytes()
            p1.write_bytes(b"alterado")
            with self.assertRaisesRegex(ValueError, "SHA divergente"):
                local.executar(self.base, raiz_local, 1, True, True)
            p1.write_bytes(original)
            self.assertFalse(raiz_local.exists())
            remoto.assert_not_called()
            d = local.executar(self.base, raiz_local, 1, True, True)
            self.assertEqual(d["resultados"][:2], antes["resultados"])
            self.assertEqual(d["manifesto"], antes["manifesto"])
            self.assertEqual(d["resultados"][2]["modo"], "local")
            self.assertEqual(d["resultados"][3]["modo"], "gee")
            self.assertEqual(d["resumo"]["lotes_concluidos"], 1)
            self.assertEqual(len(d["historico"]), 2)
            self.assertEqual(e.ler(self.rel), antes)
            self.assertTrue(parcial[0].exists())
            self.assertFalse((raiz_local / parcial[0].relative_to(self.base)).exists())
            self.assertEqual(local.executar(self.base, raiz_local, 1, True, True), d)
            remoto.assert_called_once()
            with patch.object(gee, "adquirir", adquirir), patch.object(self, "base", raiz_local):
                for eid in self.ids[4:8]:
                    self.preparar_geometrias(eid)
            d = local.executar(self.base, raiz_local, 2)
            self.assertEqual(d["resumo"]["lotes_concluidos"], 2)
            self.assertEqual(e.ler(self.rel), antes)
            remoto.assert_called_once()
