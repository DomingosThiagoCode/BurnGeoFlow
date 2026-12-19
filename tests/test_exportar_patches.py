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
