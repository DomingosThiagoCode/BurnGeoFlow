import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from shapely.geometry import Point, mapping, shape
from shapely.ops import unary_union
from burngeoflow.aquisicao.recortes_catalogo import recortar, tamanho, unir_registros
from burngeoflow.aquisicao.catalogo import catalogo
from scripts.homologar_catalogo import homologar


class Recortes(unittest.TestCase):
    def test_recompor_com_furo(self):
        g = Point(0, 0).buffer(5, 64).difference(Point(0, 0).buffer(1, 16))
        partes = recortar(mapping(g), limite=3000)
        self.assertGreater(len(partes), 1)
        self.assertLessEqual(max(map(tamanho, partes)), 3000)
        rec = unary_union([shape(i) for i in partes])
        self.assertFalse(rec.contains(Point(0, 0)))
        self.assertAlmostEqual(g.symmetric_difference(rec).area, 0, places=10)

    def test_mesma_feicao_na_divisa_e_duas_no_mesmo_dia(self):
        a = {"8:100:x": 1, "8:100:y": 1}
        b = {"8:100:x": 1, "8:200:z": 1}
        self.assertEqual(unir_registros([a, b]), {"8:100": 2, "8:200": 1})
        with self.assertRaises(ValueError):
            unir_registros([a, {"8:200:x": 1}])
        with self.assertRaises(ValueError):
            unir_registros([{"8:100:x": 2}])

    def test_releitura_sem_rede_e_adulteracao(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            area = dict(geometria=mapping(Point(0, 0).buffer(1)), origem="teste")
            inicio = fim = "2020-01-01"
            linha = dict(
                id=7,
                ano=2020,
                primeira_data=inicio,
                ultima_data=fim,
                registros_na_aoi=1,
                dias_periodo=1,
                lacunas=0,
                datas_distintas=1,
            )
            with patch(
                "scripts.homologar_catalogo.consultar_gee", return_value=[linha]
            ) as consulta:
                self.assertTrue(
                    homologar(base, area, inicio, fim, True)["cache_identico"]
                )
                self.assertEqual(
                    homologar(base, area, inicio, fim)["origem"], "cache local"
                )
                self.assertEqual(consulta.call_count, 1)
            arquivo = next(base.glob("*.json"))
            d = json.loads(arquivo.read_bytes())
            d["eventos"][0]["id"] = 9
            arquivo.write_text(json.dumps(d))
            with self.assertRaisesRegex(ValueError, "corrompido"):
                homologar(base, area, inicio, fim)

    def test_erro_nao_publica_catalogo(self):
        with TemporaryDirectory() as tmp:
            for resposta in [
                [{"id": 0, "ano": 2020}],
                [{"id": 1, "ano": 2020}] * 2,
                [{"id": 1, "ano": 2020, "dias_periodo": 3}],
            ]:
                with self.assertRaises(ValueError):
                    catalogo(
                        tmp,
                        mapping(Point(1, 1).buffer(1)),
                        "recorte",
                        "2020-01-01",
                        "2020-01-02",
                        consulta=lambda *args: resposta,
                    )
                self.assertFalse(list(Path(tmp).glob("*.json")))
