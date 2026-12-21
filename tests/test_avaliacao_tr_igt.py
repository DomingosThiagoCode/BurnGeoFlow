import unittest
from shapely.geometry import box
import pyproj

from burngeoflow.analises.incrementos import calcular_incremento
from scripts.avaliar_tr_igt_retro import angulo, avaliar, blocos, direcao, resumo


class Avaliacao(unittest.TestCase):
    def test_angulo_circular_e_cancelamento(self):
        self.assertEqual(angulo(359, 1), 2)
        self.assertEqual(angulo(0, 180), 180)

        def parte(az):
            return dict(
                area_km2=1, fracao_area_incremento=0.5, azimute_incremento_graus=az
            )

        self.assertIsNone(direcao([parte(0), parte(180)]))
        self.assertLess(angulo(direcao([parte(359), parte(1)]), 0), 1e-10)
        self.assertIsNone(direcao([]))
        self.assertIsNone(resumo([])["mediana"])

    def test_uma_data_e_calendario_divergente(self):
        d = dict(
            versao="indicadores-retro-3",
            id_incendio=1,
            serie=[dict(data="2020-01-01", rank_p2="1")],
            transicoes=[],
            incrementos=[],
        )
        self.assertEqual(avaliar(d)["pares_p2"], 0)
        d["serie"].append(dict(data="2020-01-02", rank_p2="1"))
        with self.assertRaisesRegex(ValueError, "Calendário"):
            avaliar(d)

    def test_controle_leste_oeste_e_escala(self):
        inv = pyproj.Transformer.from_crs(
            "+proj=laea +lat_0=0 +lon_0=0 +datum=WGS84 +units=m",
            "EPSG:4326",
            always_xy=True,
        )
        for escala in (1, 100, 1000):
            inicial = box(-escala, -escala, escala, escala)
            for oeste, leste, esperado in ((-2, 1, 270), (-1, 2, 90)):
                final = box(oeste * escala, -escala, leste * escala, escala)
                linha, partes, *_ = calcular_incremento(
                    inicial,
                    final,
                    inv,
                    pyproj.Geod(ellps="WGS84"),
                    evento=1,
                    dia0="2020-01-01",
                    dia1="2020-01-03",
                )
                self.assertAlmostEqual(linha["area_nova_km2"], 2 * escala**2 / 1e6)
                self.assertAlmostEqual(direcao(partes), esperado)
                self.assertAlmostEqual(linha["concentracao_direcional"], 1)

    def test_blocos_com_intervalo_de_seguranca(self):
        self.assertIsNone(blocos([[0] * 9] * 23))
        linhas = [[1] * 8 + [0.5]] * 24
        resultado = blocos(linhas)
        self.assertEqual(resultado["blocos"], [[11, 12, 6], [17, 18, 6]])
        self.assertEqual(resultado["mae"]["com_tr"], 0)
        self.assertEqual(resultado["n"], 12)
