"""Testes de contrato da série integrada a partir dos produtos experimentais v2."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from shapely.geometry import box, mapping

from burngeoflow.analises.integracao_v2 import integrar
from burngeoflow.processamento.metodologia_v2 import VERSAO, reconstruir


class IntegracaoV2(unittest.TestCase):
    def preparar(self, *, com_ancestral=True):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        raiz = Path(tmp.name)
        origem = raiz / "origem.geojson"
        geometrias = [("2020-01-01", box(0, 0, 1, 1)),
                      ("2020-01-02", box(5, 5, 6, 6)),
                      ("2020-01-05", box(5, 5, 7, 7) if com_ancestral
                       else box(8, 8, 9, 9))]
        origem.write_text(json.dumps({
            "type": "FeatureCollection",
            "features": [
                {"type": "Feature", "geometry": mapping(geo),
                 "properties": {"data": dia, "rank": 1, "id_incendio": 999}}
                for dia, geo in geometrias
            ],
        }), encoding="utf-8")
        reconstruir(origem, raiz / "derivados")
        return raiz / "derivados" / VERSAO

    def test_p1_completo_e_apenas_transicoes_observadas_do_p2(self):
        pasta = self.preparar()
        antes = {p.name: sha256(p.read_bytes()).hexdigest() for p in pasta.iterdir()}
        dados = integrar(pasta)
        self.assertEqual((dados["datas_p1"], dados["datas_p2"]), (3, 2))
        primeira = dados["observacoes"][0]
        self.assertGreater(primeira["area_total_p1_km2"], 0)
        for campo in ("rank_p2", "area_p2_km2", "representatividade_p2_pct"):
            self.assertIsNone(primeira[campo])
        self.assertAlmostEqual(dados["observacoes"][-1]["representatividade_p2_pct"], 100)
        transicao, = dados["transicoes_p2"]
        self.assertEqual((transicao["data_anterior"], transicao["data_atual"]),
                         ("2020-01-02", "2020-01-05"))
        self.assertEqual(transicao["dias_intervalo"], 3)
        self.assertTrue(transicao["lacuna_temporal"])
        self.assertGreater(transicao["area_nova_observada_m2"], 0)
        self.assertEqual(antes, {p.name: sha256(p.read_bytes()).hexdigest()
                                 for p in pasta.iterdir()})

    def test_p2_com_uma_observacao_nao_gera_transicoes(self):
        dados = integrar(self.preparar(com_ancestral=False))
        self.assertEqual(dados["datas_p2"], 1)
        self.assertEqual(dados["transicoes_p2"], [])

    def test_balanco_alterado_e_detectado_por_hash(self):
        pasta = self.preparar()
        balanco = pasta / "balanco_expansao_p2.json"
        balanco.write_bytes(balanco.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            integrar(pasta)

    def test_balanco_com_hash_atual_mas_calendario_incoerente(self):
        pasta = self.preparar()
        balanco = pasta / "balanco_expansao_p2.json"
        dados = json.loads(balanco.read_bytes())
        dados["transicoes"][0]["data_anterior"] = "2020-01-01"
        balanco.write_text(json.dumps(dados), encoding="utf-8")
        manifesto = pasta / "manifesto_metodologia.json"
        metadados = json.loads(manifesto.read_bytes())
        metadados["sha256_balanco_expansao_p2"] = sha256(balanco.read_bytes()).hexdigest()
        manifesto.write_text(json.dumps(metadados), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "calendário de P2"):
            integrar(pasta)

    def alterar_artefato(self, pasta, nome, campo_sha, alterar):
        caminho = pasta / nome
        dados = json.loads(caminho.read_bytes())
        alterar(dados)
        caminho.write_text(json.dumps(dados), encoding="utf-8")
        manifesto = pasta / "manifesto_metodologia.json"
        metadados = json.loads(manifesto.read_bytes())
        metadados[campo_sha] = sha256(caminho.read_bytes()).hexdigest()
        manifesto.write_text(json.dumps(metadados), encoding="utf-8")

    def test_geometria_p2_disjunta_com_hash_atual_e_rejeitada(self):
        pasta = self.preparar()
        self.alterar_artefato(
            pasta, "P2_regiao_movel_999.geojson", "sha256_p2_v2",
            lambda dados: dados["features"][-1].update(geometry=mapping(box(12, 12, 13, 13))),
        )
        with self.assertRaisesRegex(ValueError, "Geometria P2 diverge"):
            integrar(pasta)

    def test_grafo_ausente_e_percurso_removido_sao_rejeitados(self):
        pasta = self.preparar()
        nome = "grafo_temporal_p1.json"
        self.alterar_artefato(
            pasta, nome, "sha256_grafo_temporal_p1",
            lambda dados: dados["transicoes"][-1]["arestas"].clear(),
        )
        with self.assertRaisesRegex(ValueError, "Percurso P2 ausente"):
            integrar(pasta)
        (pasta / nome).unlink()
        with self.assertRaises(FileNotFoundError):
            integrar(pasta)

    def test_balanco_com_hash_atual_e_particao_incoerente_e_rejeitado(self):
        pasta = self.preparar()
        self.alterar_artefato(
            pasta, "balanco_expansao_p2.json", "sha256_balanco_expansao_p2",
            lambda dados: dados["transicoes"][0].update(expansao_bruta_m2=0),
        )
        with self.assertRaisesRegex(ValueError, "Balanço de áreas não fecha"):
            integrar(pasta)

    def test_manifesto_antigo_nao_encobre_falha_mais_recente(self):
        pasta = self.preparar()
        estado = pasta / "estado_preprocessamento.json"
        dados = json.loads(estado.read_bytes())
        dados["estado"] = "bloqueado_topologia"
        estado.write_text(json.dumps(dados), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "sem conclusão"):
            integrar(pasta)


if __name__ == "__main__":
    unittest.main()
