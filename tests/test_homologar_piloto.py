import json
from copy import deepcopy
from math import nextafter, inf
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from shapely.geometry import box, mapping

from burngeoflow.processamento.patches import exportar
from scripts import homologar_piloto as piloto
from scripts import consolidar_piloto as consolidacao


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

    def gerar_relatorio(self):
        self.preparar()
        catalogo = dict(
            origem="cache local", inicio="2020-09-01", fim="2020-09-01",
            ids_distintos=0, eventos_ano=0, registros=0, recortes=1,
            cache_identico=True, eventos_sha256=consolidacao.digest([]),
            hash_aoi=consolidacao.digest(piloto.DESENHO["geometria"]),
        )

        def conferencia(pasta, eid):
            meta = json.loads((pasta / f"aquisicao_{eid}.json").read_bytes())
            return dict(
                id_incendio=eid, datas=meta["datas"], paginas=1,
                sha256_p1_original=piloto.hash_file(pasta / f"P1_componentes_{eid}.geojson"),
                equivalente_apos_normalizar_fim_de_linha=True,
            )

        with patch.object(piloto, "homologar", return_value=catalogo), \
             patch.object(piloto, "conferir", side_effect=conferencia):
            piloto.executar(self.base, 1, False)
        return consolidacao.ler(self.destino)

    def test_consolidacao_portatil_e_rodada_parcial(self):
        d = self.gerar_relatorio()
        self.assertFalse(consolidacao.consolidar([self.destino])["catalogo_gee_registrado"])
        with self.assertRaisesRegex(ValueError, "Ordem"):
            consolidacao.consolidar([self.destino, self.destino])
        arquivos = [self.destino]
        for n in (2, 3):
            rodada = deepcopy(d)
            rodada.update(rodada=n, catalogo={},
                          candidatos=[c for c in self.candidatos if c["rodada"] == n])
            for item, candidato in zip(rodada["resultados"], rodada["candidatos"]):
                item["id"] = item["avaliacao"]["id"] = candidato["id"]
                item["conferencia"]["id_incendio"] = candidato["id"]
                item["segmentacao"]["id_incendio"] = candidato["id"]
                item["diferenca_datas_aoi"] = item["datas_p1"] - candidato["datas_aoi"]
            arquivos.append(self.pasta / f"rodada-{n}.json")
            piloto.registrar(arquivos[-1], rodada)
        resumo = consolidacao.consolidar(arquivos)
        self.assertEqual(resumo["conferidos"], 12)
        self.assertEqual(resumo["totais"]["pares_p2"], 15)
        self.assertFalse(resumo["validacao_externa"])
        rodada.update(concluida=False, resultados=rodada["resultados"][:1])
        piloto.registrar(arquivos[-1], rodada)
        resumo = consolidacao.consolidar(arquivos)
        self.assertEqual(resumo["conferidos"], 9)
        self.assertEqual(len(resumo["pendentes_na_rodada"]), 3)
        self.assertFalse(resumo["ultima_rodada_concluida"])

    def test_inconsistencias_com_sha_recalculado(self):
        original = self.gerar_relatorio()
        for campo in ("codigo", "data", "cobertura", "catalogo", "id", "bic", "concentracao"):
            with self.subTest(campo=campo):
                d = deepcopy(original)
                item = d["resultados"][1]
                if campo == "codigo":
                    d["codigo"]["executar_pipeline.py"] = "0"*64
                elif campo == "data":
                    item["inicio_p1"] = "2022-01-01"
                elif campo == "cobertura":
                    d["cobertura"]["pares_p2"] += 1
                elif campo == "catalogo":
                    d["catalogo"]["Brasil"]["cache_identico"] = False
                elif campo == "id":
                    item["id"] = 24194371
                elif campo == "bic":
                    item["segmentacao"]["cenarios"].pop()
                else:
                    item["avaliacao"]["concentracao"]["maximo"] = 1.1
                piloto.gravar(self.destino, {**d, "sha256_relatorio": consolidacao.digest(d)})
                with self.assertRaises(ValueError):
                    consolidacao.consolidar([self.destino])
        original["resultados"][1]["avaliacao"]["concentracao"]["maximo"] = nextafter(1.0, inf)
        piloto.registrar(self.destino, original)
        resumo = consolidacao.consolidar([self.destino])
        self.assertTrue(resumo["eventos"][1]["alerta_arredondamento"])
        self.destino.write_text('{"rodada": 1, "rodada": 2}')
        with self.assertRaisesRegex(ValueError, "duplicada"):
            consolidacao.ler(self.destino)

    def test_cobertura_mantem_estrato_e_casos_sem_pares(self):
        self.gerar_relatorio()
        d = consolidacao.consolidar([self.destino])
        simples = d["por_estrato"]["1"]
        self.assertEqual((simples["planejados"], simples["conferidos"]), (3, 1))
        self.assertEqual(simples["eventos_com_par_p2"], 0)
        self.assertEqual(d["por_rodada"]["1"], d["totais"])
        self.assertEqual(d["totais"]["eventos_com_par_p2"], 3)
        self.assertEqual(d["totais"]["eventos_com_blocos"], 0)
        self.assertTrue(all(i["comparacao_blocos"] is None for i in d["eventos"]))
        # O terceiro caso sintético tem 3 datas reais e foi sorteado para 8–30.
        self.assertEqual(d["por_estrato"]["8-30"]["datas_p1"], 3)
        self.assertEqual(d["eventos"][2]["diferenca_datas_aoi"], -9)

    def test_comparacao_por_blocos_e_sinal_do_erro(self):
        a = dict(concentracao=dict(n=33), pares_p2=34, sem_ganho=1,
                 concentracao_por_blocos=dict(
                     n=16, blocos=[[16, 17, 8], [24, 25, 8]],
                     mae=dict(media=0.3, p1=0.2, p1_representatividade=0.15, com_tr=0.18)))
        c = consolidacao.comparar_blocos(a)
        self.assertAlmostEqual(c["delta_tr_forma_vs_p1"], -0.02)
        self.assertAlmostEqual(c["delta_tr_forma_vs_representatividade"], 0.03)
        a["concentracao_por_blocos"]["blocos"][0][0] += 1
        with self.assertRaisesRegex(ValueError, "Partição"):
            consolidacao.comparar_blocos(a)
        a["concentracao"]["n"] = 23
        with self.assertRaisesRegex(ValueError, "insuficiente"):
            consolidacao.comparar_blocos(a)
        a["concentracao_por_blocos"] = None
        self.assertIsNone(consolidacao.comparar_blocos(a))
        a["concentracao"]["n"] = 24
        with self.assertRaisesRegex(ValueError, "Partição"):
            consolidacao.comparar_blocos(a)

    def test_efeitos_por_incendio_com_pesos_iguais_e_serie_ausente(self):
        def linha(eid, n, erro):
            return dict(id=eid, comparacao_blocos=dict(
                n_teste=n, mae=dict(media=0.2, p1=0.1, p1_representatividade=0.25, com_tr=erro)))
        sem = dict(id=4, comparacao_blocos=None)
        casos = [linha(1, 100, 0.05), linha(2, 16, 0.30), linha(3, 22, 0.25), sem]
        r = consolidacao.efeito_por_evento(casos)
        self.assertAlmostEqual(r["media"], -0.05)
        self.assertEqual(r["mediana"], 0)
        self.assertEqual(r["sem_blocos"], [4])
        self.assertEqual((r["menor_erro"], r["maior_erro"], r["empates"]), (1, 1, 1))
        self.assertAlmostEqual(r["retirando_um_evento"][0]["media"], 0.025)
        self.assertIsNone(consolidacao.efeito_por_evento([sem])["media"])
        self.assertEqual(consolidacao.efeito_por_evento(casos[:1])["retirando_um_evento"], [])
        with self.assertRaisesRegex(ValueError, "duplicado"):
            consolidacao.efeito_por_evento(casos + [sem])
