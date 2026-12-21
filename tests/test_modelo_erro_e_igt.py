from datetime import date, timedelta
from math import log, pi
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import json
from scripts.sensibilidade_bic_p1 import sensibilidade

import numpy as np
import pyproj
from shapely.geometry import box

from burngeoflow.analises.incrementos import calcular_incremento
from burngeoflow.analises.tr_igt import direcoes_reducao
from burngeoflow.analises.segmentacao_bic_retro import comparar
from scripts.avaliar_tr_igt_retro import angulo


class Metodologia(unittest.TestCase):
    def test_gls_independente_por_covariancia_densa(self):
        x = np.array([0, 1, 4, 7, 8, 10, 11, 15])
        y = np.array([1, 2, 2, 3, 3, 6, 7, 8.0])
        linhas = [
            dict(data=str(date(2020, 1, 1) + timedelta(days=int(i))), total_km2=a)
            for i, a in zip(x, y)
        ]
        for rho in [0, 0.5, 0.9]:
            r = comparar(
                linhas, min_observacoes=3, min_dias=0, max_quebras=1, rho_diario=rho
            )
            R = rho ** np.abs(x[:, None] - x[None, :])
            W = np.linalg.inv(R)
            for c in r["candidatos"]:
                X = np.column_stack([np.ones(len(x)), x])
                if c["indices_quebra"]:
                    k = c["indices_quebra"][0]
                    h = (x >= x[k]).astype(float)
                    if c["familia"] == "continuo":
                        X = np.column_stack([X, h * (x - x[k])])
                    else:
                        X = np.column_stack([X, h, h * x])
                beta = np.linalg.solve(X.T @ W @ X, X.T @ W @ y)
                v = y - X @ beta
                n = len(x)
                ll = -0.5 * (
                    n * (1 + log(2 * pi) + log((v @ W @ v) / n))
                    + np.linalg.slogdet(R)[1]
                )
                self.assertAlmostEqual(c["log_verossimilhanca"], ll, places=8)
                self.assertEqual(c["k"], X.shape[1] + len(c["indices_quebra"]) + 1)
                self.assertAlmostEqual(c["bic"], c["k"] * log(n) - 2 * ll, places=8)
                self.assertAlmostEqual(c["sse_km4"], v @ v, places=8)

    def test_evento_curto_nao_simula_estabilidade(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)
            csv = b"data,total_km2,rank_p2\n2020-01-01,1,1\n"
            (p / "serie.csv").write_bytes(csv)
            (p / "manifesto.json").write_text(
                json.dumps(
                    dict(
                        versao="patches-retro-1",
                        id_incendio=44,
                        datas_p1=1,
                        sha256_serie=sha256(csv).hexdigest(),
                    )
                )
            )
            resultado = sensibilidade(p)
            self.assertEqual(resultado["estado"], "cobertura_insuficiente")
            self.assertEqual(len(resultado["cenarios"]), 12)
            self.assertTrue(all(c["quebras"] is None for c in resultado["cenarios"]))

    def test_rho_fixo_invalido(self):
        for rho in (True, -1, 1, float("nan"), 2):
            with self.assertRaisesRegex(ValueError, "Correlação"):
                comparar(
                    [], min_observacoes=3, min_dias=0, max_quebras=1, rho_diario=rho
                )

    def test_cenarios_figura_3(self):
        inv = pyproj.Transformer.from_crs(
            "+proj=laea +lat_0=0 +lon_0=0 +datum=WGS84 +units=m",
            "EPSG:4326",
            always_xy=True,
        )
        geod = pyproj.Geod(ellps="WGS84")
        opts = dict(evento=1, dia0="2020-01-01", dia1="2020-01-02")
        for g0, g1, ganhos, perdas in [
            (box(-1, -1, 1, 1), box(-1, -1, 2, 1), [90], []),
            (box(-2, -1, 2, 1), box(-1, -2, 1, 2), [0, 180], [90, 270]),
            (box(-2, -1, 0, 1), box(-1, -1, 1, 1), [90], [90]),
        ]:
            linha, mais, _ = calcular_incremento(g0, g1, inv, geod, **opts)
            menos, area, erro = direcoes_reducao(g0, g1, inv, geod, **opts)
            self.assertEqual(len(mais), len(ganhos))
            self.assertEqual(len(menos), len(perdas))
            for a in ganhos:
                self.assertTrue(
                    any(angulo(a, p["azimute_incremento_graus"]) < 1e-6 for p in mais)
                )
            for a in perdas:
                self.assertTrue(
                    any(angulo(a, p["azimute_reducao_graus"]) < 1e-6 for p in menos)
                )
            self.assertAlmostEqual(
                (linha["area_nova_km2"] - area) * 1e6, g1.area - g0.area
            )
            self.assertEqual(erro, 0)
            if len(ganhos) == 2:
                self.assertIsNone(linha["azimute_medio_ponderado_graus"])
