import copy
import csv
import shutil
from unittest.mock import patch
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from shapely.geometry import box, mapping
from burngeoflow.analises import indicadores_patches as ip
from burngeoflow.analises.indicadores_patches import VERSAO
from burngeoflow.processamento.patches import exportar
from scripts.auditar_formulas_retro import audit


class AuditoriaFormulas(unittest.TestCase):
    def publicacao(self, root, grupos):
        origem = root/"origem.geojson"
        origem.write_text(json.dumps({"type":"FeatureCollection","features":[
            {"type":"Feature","geometry":mapping(g),"properties":{
                "id_incendio":123,"data":d,"rank":rank}}
            for d, gs in grupos for rank,g in enumerate(gs,1)]}))
        pub = exportar(origem,root/"123",123).parent
        doc = json.loads((pub/VERSAO/"indicadores.json").read_text())
        return pub, doc

    def test_fusao_lacuna_e_estabilidade_detecta_indicadores_adulterados(self):
        a = box(-56,-17,-55.99,-16.99)
        b = box(-55.98,-17,-55.965,-16.99)
        merged = box(-56,-17,-55.965,-16.99)
        with TemporaryDirectory() as tmp:
            pub,doc = self.publicacao(Path(tmp),[
                ("2020-01-01",[a,b]),("2020-01-03",[merged]),
                ("2020-01-04",[merged])])
            result = audit(pub,doc)
            self.assertEqual(result["falhas"],0,result)
            self.assertTrue(result["documento_assinado"])
            self.assertGreater(result["verificacoes"],100)
            # Simula corrupção em quatro famílias distintas de resultados.
            for table,field,value in (
                ("metricas_patch","indice_forma",99),
                ("segmentos","distancia_geodesica_km",99),
                ("indicadores","tr_razao_area_atual_anterior",99),
                ("transicoes","igt_concentracao_direcional",99)):
                altered = copy.deepcopy(doc)
                altered[table][0][field] = value
                self.assertGreater(audit(pub,altered)["falhas"],0,field)
            self.assertIsNone(doc["transicoes"][-1]["igt_azimute_medio_ponderado_graus"])
            self.assertIsNone(doc["indicadores"][-1]["tr_relativo_norte"])

    def test_retomada_depois_de_falha_na_gravacao_do_derivado(self):
        with TemporaryDirectory() as tmp:
            pub,doc = self.publicacao(Path(tmp),[
                ("2020-01-01",[box(-56,-17,-55.99,-16.99)]),
                ("2020-01-02",[box(-56,-17,-55.98,-16.99)])])
            cache = pub/VERSAO
            hashes = {p.name:p.read_bytes() for p in pub.iterdir() if p.is_file()}
            original = {p.name:p.read_bytes() for p in cache.iterdir()}
            shutil.rmtree(cache)
            meta = json.loads((pub/"manifesto.json").read_text())
            with (pub/"serie.csv").open() as f:
                rows = list(csv.DictReader(f))
            with patch.object(ip,"_csv",side_effect=OSError("interrupção simulada")):
                with self.assertRaisesRegex(OSError,"interrupção simulada"):
                    ip.obter(pub,123,meta,rows)
            self.assertFalse(cache.exists())
            self.assertEqual(json.loads(json.dumps(ip.obter(pub,123,meta,rows))),doc)
            self.assertEqual({p.name:p.read_bytes() for p in cache.iterdir()},original)
            with patch.object(ip,"calcular",side_effect=AssertionError("recálculo indevido")):
                self.assertEqual(ip.obter(pub,123,meta,rows),doc)
            self.assertEqual({p.name:p.read_bytes() for p in pub.iterdir() if p.is_file()},hashes)

    def test_uma_data_sem_inventar_transicao_e_fonte_alterada(self):
        with TemporaryDirectory() as tmp:
            pub,doc = self.publicacao(Path(tmp),[
                ("2020-01-01",[box(-56,-17,-55.99,-16.99)])])
            self.assertEqual(audit(pub,doc)["falhas"],0)
            self.assertEqual(doc["indicadores"],[])
            self.assertEqual(doc["segmentos"],[])
            with (pub/"serie.csv").open("ab") as f:
                f.write(b"\n")
            with self.assertRaisesRegex(ValueError,"Hash fonte incompatível|não correspondem"):
                audit(pub,doc)


if __name__ == "__main__":
    unittest.main()
