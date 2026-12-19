"""Expectativas analíticas dos descritores geométricos de TR e IGT."""
import unittest

import pyproj
from shapely.geometry import box

from burngeoflow.analises.incrementos import calcular_incremento
from burngeoflow.analises.paisagem import Patch
from burngeoflow.analises.regioes_moveis import indicadores_poligono


class DescritoresGeometricos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        laea = "+proj=laea +lon_0=0 +lat_0=0 +datum=WGS84 +units=m +no_defs"
        cls.inverso = pyproj.Transformer.from_crs(laea, "EPSG:4326", always_xy=True)
        cls.geod = pyproj.Geod(ellps="WGS84")

    def descrever(self, anterior, atual):
        p1 = Patch("2020-01-01", 999, 1, anterior.area / 1e6, anterior)
        p2 = Patch("2020-01-04", 999, 1, atual.area / 1e6, atual)
        tr = indicadores_poligono(p1, p2, 3)
        igt, partes, _ = calcular_incremento(
            anterior, atual, self.inverso, self.geod,
            evento=999, dia0="2020-01-01", dia1="2020-01-04",
        )
        self.assertAlmostEqual(tr["area_nova_p2_km2"], igt["area_nova_km2"])
        self.assertAlmostEqual(tr["area_perdida_p2_km2"], igt["area_perdida_km2"])
        return tr, igt, partes

    def test_sem_mudanca(self):
        geometria = box(-500, -500, 500, 500)
        tr, igt, partes = self.descrever(geometria, geometria)
        self.assertEqual(tr["jaccard_geometrico"], 1)
        self.assertEqual(tr["incremento_liquido_km2"], 0)
        self.assertEqual(igt["numero_componentes_incremento"], 0)
        self.assertEqual(partes, [])
        self.assertIsNone(igt["concentracao_direcional"])
        self.assertIsNone(igt["azimute_medio_ponderado_graus"])

    def test_expansao_simetrica(self):
        tr, igt, _ = self.descrever(box(-500, -500, 500, 500),
                                     box(-1000, -1000, 1000, 1000))
        for sentido in ("norte", "sul", "leste", "oeste"):
            self.assertEqual(tr[f"avanco_{sentido}_km"], .5)
        self.assertEqual(tr["retencao_area_anterior_pct"], 100)
        self.assertEqual(igt["area_nova_km2"], 3)
        self.assertEqual(igt["concentracao_direcional"], 0)
        self.assertIsNone(igt["azimute_medio_ponderado_graus"])

    def test_expansao_unilateral_em_duas_escalas(self):
        for escala in (1, 2):
            with self.subTest(escala=escala):
                tr, igt, _ = self.descrever(box(0, 0, 1000 * escala, 1000 * escala),
                                             box(0, 0, 2000 * escala, 1000 * escala))
                self.assertEqual(tr["avanco_leste_km"], escala)
                self.assertEqual(tr["avanco_oeste_km"], 0)
                self.assertEqual(tr["jaccard_geometrico"], .5)
                self.assertEqual(igt["area_nova_km2"], escala**2)
                self.assertAlmostEqual(igt["azimute_medio_ponderado_graus"], 90, delta=.1)
                self.assertEqual(igt["dias_intervalo"], 3)
