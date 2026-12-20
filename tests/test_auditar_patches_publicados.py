import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from shapely.geometry import box, mapping
from burngeoflow.processamento.patches import exportar
from scripts.auditar_patches_publicados import auditar


class AuditoriaPublicacao(unittest.TestCase):
    def test_fusao_e_integridade_da_publicacao(self):
        with TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            origem = raiz/"fonte.geojson"
            a = box(-56, -17, -55.99, -16.99)
            b = box(-55.98, -17, -55.96, -16.99)
            unido = box(-56, -17, -55.96, -16.99)
            origem.write_text(json.dumps({
                "type": "FeatureCollection",
                "features": [
                    {"type": "Feature", "geometry": mapping(g), "properties": {
                        "data": f"2020-01-0{i+1}", "id_incendio": 123, "rank": j}}
                    for i, gs in enumerate([[a, b], [unido]])
                    for j,g in enumerate(gs, 1)
                ]}), encoding="utf8")
            pub = exportar(origem, raiz/"123", 123).parent
            r = auditar(pub, origem)
            self.assertEqual((r["datas_p1"], r["datas_p2"], r["componentes_data"]), (2,2,3))
            self.assertEqual(r["falhas"], [])
            self.assertGreater(r["totais_transicoes_p2"]["nova_km2"], 0)
            self.assertGreater(r["totais_transicoes_p2"]["incorporada_km2"], 0)
            self.assertLess(r["residuos_max_m2"]["particao_d005_m2"], 1e-4)
            self.assertFalse(r["validacao_externa"])
            # A mesma geometria com bytes alterados não é a fonte assinada.
            origem.write_bytes(origem.read_bytes()+b"\n")
            with self.assertRaisesRegex(ValueError, "SHA-256 divergente: fonte"):
                auditar(pub, origem)


if __name__ == "__main__":
    unittest.main()
