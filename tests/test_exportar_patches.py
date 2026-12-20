import csv
import json
import unittest
import tempfile
import zipfile
from pathlib import Path
from shapely.geometry import box, mapping
from burngeoflow.processamento.patches import exportar


class TestPatches(unittest.TestCase):
    def test_contato_calendario_e_zip(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "entrada.geojson"
            features = []
            for dia, geoms in enumerate(
                [
                    [box(0, 0, 1, 1)],
                    [box(3, 3, 5, 5), box(0, 0, 1, 1)],
                    [box(3, 3, 5, 5), box(5, 5, 6, 6), box(0, 0, 1, 1)],
                ],
                1,
            ):
                for rank, geom in enumerate(geoms, 1):
                    features.append(
                        dict(
                            type="Feature",
                            geometry=mapping(geom),
                            properties=dict(
                                data=f"2020-01-0{dia}", rank=rank, id_incendio=123
                            ),
                        )
                    )
            p.write_text(
                json.dumps(dict(type="FeatureCollection", features=features)),
                encoding="utf8",
            )
            with zipfile.ZipFile(exportar(p, Path(d), 123)) as z:
                self.assertIsNone(z.testzip())
                m = json.loads(z.read("manifesto.json"))
                self.assertEqual((m["datas_p1"], m["datas_p2"]), (3, 2))
                self.assertEqual(m["verificacao"]["registros_p1"], 5)
                self.assertEqual(m["inicio_p2"], "2020-01-02")
            with self.assertRaises(ValueError):
                exportar(p, Path(d), 456)

    def test_cli_uma_e_duas_observacoes_sem_analise_legada(self):
        from executar_pipeline import main

        for n in (1, 2):
            with self.subTest(datas=n), tempfile.TemporaryDirectory() as d:
                raiz = Path(d)
                p = raiz / "entrada.geojson"
                features = []
                for i in range(n):
                    dia = f"2020-01-0{1 + 2*i}"
                    geoms = [
                        box(-56, -17, -55.99 + i * .01, -16.99),
                        box(-55, -17, -54.998, -16.998),
                    ]
                    for rank, geom in enumerate(geoms, 1):
                        features.append(dict(
                            type="Feature", geometry=mapping(geom),
                            properties=dict(data=dia, rank=rank, id_incendio=123),
                        ))
                p.write_text(json.dumps(dict(type="FeatureCollection", features=features)),
                             encoding="utf8")
                saida = raiz / "execucao"
                self.assertEqual(main(["--id", "123", "--origem", "local", "--patches",
                                       "--p1", str(p), "--saida", str(saida)]), 0)
                pacotes = list(saida.glob("patches/*/BurnGeoFlow_123.zip"))
                self.assertEqual(len(pacotes), 1)
                self.assertFalse((saida / "resultados").exists())
                with zipfile.ZipFile(pacotes[0]) as z:
                    self.assertIsNone(z.testzip())
                    m = json.loads(z.read("manifesto.json"))
                    self.assertEqual((m["datas_p1"], m["datas_p2"]), (n, n))
                    self.assertEqual((m["transicoes_p1"], m["transicoes_p2"]), (n-1, n-1))
                    self.assertEqual(m["analise_temporal_aplicavel_p2"], n > 1)
                    p2 = json.loads(z.read("P2_regiao_movel_123.geojson"))
                    self.assertEqual(len(p2["features"]), n)
                    self.assertTrue(all(f["properties"]["rank"] == 1 for f in p2["features"]))
                    linhas = list(csv.DictReader(z.read("serie.csv").decode().splitlines()))
                    for campo in ("dias", "nova_p2_km2", "incorporada_km2", "perda_p2_km2"):
                        self.assertEqual(linhas[0][campo], "")
                    if n == 2:
                        self.assertEqual(linhas[1]["dias"], "2")
                        self.assertGreater(float(linhas[1]["nova_p2_km2"]), 0)
