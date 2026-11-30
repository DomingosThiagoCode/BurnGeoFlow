"""A preparação não publica geometrias inválidas nem perde contatos D-002."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from shapely.geometry import Polygon, box, mapping

from burngeoflow.processamento import metodologia_v2


class TestGeometriasMetodologiaV2(unittest.TestCase):
    def setUp(self):
        pasta = Path(self.enterContext(TemporaryDirectory()))
        self.origem = pasta / "origem.geojson"
        self.saida = pasta / "derivados"
        self.pasta_versao = self.saida / metodologia_v2.VERSAO

    def escrever_origem(self, geometrias):
        feicoes = [
            {
                "type": "Feature",
                "geometry": mapping(g),
                "properties": {"id_incendio": 99, "data": "2020-01-01", "rank": rank},
            }
            for rank, g in enumerate(geometrias, start=1)
        ]
        self.origem.write_text(
            json.dumps({"type": "FeatureCollection", "features": feicoes}),
            encoding="utf-8",
        )

    def ler_bloqueio(self):
        self.assertFalse((self.pasta_versao / "manifesto_metodologia.json").exists())
        self.assertEqual(list(self.pasta_versao.glob("*.geojson")), [])
        estado = json.loads((self.pasta_versao / "estado_preprocessamento.json").read_text())
        self.assertEqual(estado["estado"], "bloqueado_topologia")
        return json.loads((self.pasta_versao / "diagnostico_bloqueio.json").read_text())

    def test_vertice_no_interior_de_borda_perdido_na_projecao_bloqueia(self):
        retangulo = box(-58, -18, -57.98, -17.98)
        triangulo = Polygon([(-57.98, -17.99), (-57.976, -17.995), (-57.976, -17.985)])
        self.assertEqual(retangulo.intersection(triangulo).geom_type, "Point")
        self.escrever_origem([retangulo, triangulo])

        with self.assertRaisesRegex(metodologia_v2.ErroMetodologia, "eliminou contato"):
            metodologia_v2.reconstruir(self.origem, self.saida)

        detalhes = self.ler_bloqueio()["detalhes"]
        self.assertEqual(detalhes["data"], "2020-01-01")
        self.assertEqual(detalhes["ranks"], [1, 2])
        self.assertEqual(detalhes["intersecao_origem_wgs84"], "Point")
        self.assertGreater(detalhes["distancia_laea_m"], 0)

    def test_exportacao_com_autointersecao_bloqueia_antes_de_escrever(self):
        self.escrever_origem([box(-58, -18, -57.98, -17.98)])
        evento, datas, transforms = metodologia_v2._carregar(self.origem)
        # A injeção controla apenas a transformação de saída da geometria LAEA.
        # A transformação real da entrada e a preparação dos componentes continuam ativas.
        transforms["to_wgs84"] = Mock()
        transforms["to_wgs84"].transform.return_value = (
            [-58, -57.98, -57.98, -58, -58],
            [-18, -17.98, -18, -17.98, -18],
        )
        com_retorno_invalido = (evento, datas, transforms)

        with patch.object(metodologia_v2, "_carregar", return_value=com_retorno_invalido):
            with self.assertRaisesRegex(metodologia_v2.ErroMetodologia, "exportação WGS84"):
                metodologia_v2.reconstruir(self.origem, self.saida)

        detalhes = self.ler_bloqueio()["detalhes"]
        self.assertEqual(detalhes["tipo"], "geometria_exportada_invalida")
        self.assertEqual(detalhes["rank"], 1)
        self.assertEqual(detalhes["ranks_origem"], [1])
        self.assertIn("Self-intersection", detalhes["motivo"])
