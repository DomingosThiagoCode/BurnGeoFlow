import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import pyproj
from shapely.geometry import box, mapping

from burngeoflow.analises.indicadores_patches import VERSAO, razoes_tr
from burngeoflow.analises.tr_igt import azimute_centroide_incremento
from burngeoflow.processamento.patches import exportar
from scripts.auditar_linhagens_retro import auditar, calcular_grafo, componentes_internos


def segmentos(n, s, e, w):
    return [dict(ponto=d,delta_x_laea_km=x,delta_y_laea_km=y) for d,x,y in (
        ("norte",0,n),("sul",0,s),("leste",e,0),("oeste",w,0))]


class RazoesTestes(unittest.TestCase):
    def test_expansao_uniforme_e_assimetria(self):
        tr=dict(area_anterior_km2=1,area_atual_km2=4,
                indice_forma_anterior=1.2,indice_forma_atual=1.2)
        r=razoes_tr(tr,segmentos(0.5,-0.5,0.5,-0.5))
        self.assertEqual(r["tr_razao_area_atual_anterior"],4)
        self.assertEqual(r["tr_variacao_area_pct"],300)
        self.assertEqual(r["tr_razao_forma_atual_anterior"],1)
        self.assertEqual(r["tr_extent_ns_km"],1)
        self.assertEqual(r["tr_extent_lo_km"],1)
        self.assertEqual(r["tr_assimetria_ns_lo"],1)
        self.assertEqual(r["tr_relativo_norte"],.5)
        self.assertEqual(r["tr_relativo_sul"],-.5)

    def test_translacao_e_expansao_unilateral(self):
        tr=dict(area_anterior_km2=1,area_atual_km2=1,
                indice_forma_anterior=1.2,indice_forma_atual=1.2)
        r=razoes_tr(tr,segmentos(2,2,3,3))
        for k in ("tr_assimetria_ns_lo","tr_relativo_norte","tr_relativo_sul",
                  "tr_relativo_leste","tr_relativo_oeste"):
            self.assertIsNone(r[k])
        r=razoes_tr(tr,segmentos(0,0,2,0))
        self.assertEqual(r["tr_assimetria_ns_lo"],0)
        self.assertEqual(r["tr_relativo_leste"],1)
        self.assertIsNone(r["tr_relativo_norte"])
        r=razoes_tr(tr,segmentos(1,0,0,0))
        self.assertIsNone(r["tr_assimetria_ns_lo"])

    def test_reducao_preserva_sinais_e_razoes(self):
        tr=dict(area_anterior_km2=4,area_atual_km2=1,
                indice_forma_anterior=2,indice_forma_atual=1)
        r=razoes_tr(tr,segmentos(-.5,.5,-.5,.5))
        self.assertEqual(r["tr_razao_area_atual_anterior"],.25)
        self.assertEqual(r["tr_razao_forma_atual_anterior"],.5)
        self.assertEqual(r["tr_variacao_area_pct"],-75)
        self.assertEqual(r["tr_relativo_norte"],-.5)
        self.assertEqual(r["tr_relativo_sul"],.5)

    def test_direcao_do_centroide_do_ganho(self):
        inv=pyproj.Transformer.from_crs("EPSG:3857","EPSG:4326",always_xy=True)
        geod=pyproj.Geod(ellps="WGS84")
        a=box(0,0,1000,1000)
        leste=box(0,0,3000,1000).difference(a)
        self.assertAlmostEqual(azimute_centroide_incremento(a,leste,inv,geod),90,places=3)
        self.assertIsNone(azimute_centroide_incremento(a,a.difference(a),inv,geod))
        self.assertIsNone(azimute_centroide_incremento(a,box(-500,-500,1500,1500).difference(a),inv,geod))


class GrafoTestes(unittest.TestCase):
    def test_oraculo_fusao_divisao_contato_e_perda(self):
        # A e B convergem. C apenas toca D, não é ancestral.
        a,b,c=box(0,0,1,1),box(2,0,3,1),box(10,0,11,1)
        d=box(11,0,12,1)
        m=box(0,0,3,1)
        grupos={"2020-01-01":{1:a,2:b,3:c},
                "2020-01-03":{1:m,2:d},
                "2020-01-04":{1:box(0,0,1,1),2:box(2,0,3,1)}}
        v,t,_,_,contatos=calcular_grafo(grupos)
        self.assertEqual(len(v),4)
        self.assertEqual(contatos,1)
        self.assertEqual(t["2020-01-01","2020-01-03"],dict(
            dias_intervalo=2,eventos_convergencia=1,eventos_divisao=0,
            eventos_surgimento_sem_sobreposicao=1,eventos_desaparecimento=1))
        self.assertEqual(t["2020-01-03","2020-01-04"]["eventos_divisao"],1)

    def test_multipoligono_conectado_por_vertice_nao_por_proximidade(self):
        from shapely.geometry import MultiPolygon
        self.assertEqual(componentes_internos(MultiPolygon([box(0,0,1,1),box(1,1,2,2)])),1)
        self.assertEqual(componentes_internos(MultiPolygon([box(0,0,1,1),box(1.01,1.01,2,2)])),2)

    def test_exportacao_atual_e_deteccao_de_adulteracao(self):
        with TemporaryDirectory() as tmp:
            base=Path(tmp)
            a,b=box(-56,-17,-55.99,-16.99),box(-55.98,-17,-55.96,-16.99)
            unido=box(-56,-17,-55.96,-16.99)
            fonte=base/"fonte.geojson"
            fonte.write_text(json.dumps({"type":"FeatureCollection","features":[
                {"type":"Feature","geometry":mapping(g),"properties":{
                    "id_incendio":123,"data":f"2020-01-0{i+1}","rank":j}}
                for i,gs in enumerate([[a,b],[unido]]) for j,g in enumerate(gs,1)]}))
            pub=exportar(fonte,base/"123",123).parent
            docpath=pub/VERSAO/"indicadores.json"
            doc=json.loads(docpath.read_text())
            self.assertEqual(doc["versao"],VERSAO)
            self.assertEqual(doc["serie"][-1]["representatividade_p2_pct"],100)
            self.assertIsNotNone(doc["transicoes"][0]["igt_azimute_centroide_area_nova_graus"])
            self.assertIn("igt_erro_fechamento_area_m2",doc["transicoes"][0])
            self.assertIn("tr_razao_area_atual_anterior",doc["indicadores"][0])
            self.assertIn("geos",doc["ambiente"])
            r=auditar(pub,docpath)
            self.assertEqual(r["falhas"],[])
            self.assertEqual(r["vinculos_positivos"],2)
            self.assertTrue(r["assinatura_indicadores_conferida"])
            doc["vinculos"].pop()
            doc["transicoes"][0]["eventos_convergencia"]=0
            adulterado=base/"adulterado.json"
            adulterado.write_text(json.dumps(doc))
            r=auditar(pub,adulterado)
            self.assertEqual({f["contrato"] for f in r["falhas"]},
                             {"vinculo_ausente","eventos_convergencia"})


class ReparosTestes(unittest.TestCase):
    def test_bowtie_referencia_invalida_nao_e_area_verdadeira(self):
        from shapely.geometry import Polygon
        from scripts.auditar_reparos_laea import diagnosticar_reparo
        g=Polygon([(0,0),(2,2),(0,2),(2,0),(0,0)])
        self.assertFalse(g.is_valid)
        r=diagnosticar_reparo(g)
        self.assertEqual(r["area_invalida_referencia_m2"],0)
        self.assertEqual(r["area_linework_m2"],2)
        self.assertEqual(r["area_structure_m2"],2)
        self.assertEqual(r["diferenca_simetrica_variantes_m2"],0)
        self.assertTrue(r["variantes_poligonais_validas"])


class ProvenienciaTestes(unittest.TestCase):
    def test_publicacao_atual_independe_do_rastreamento_progressivo_e_rejeita_mutacao(self):
        import csv
        import shutil
        from unittest.mock import patch
        from burngeoflow.analises import indicadores_patches as ip
        with TemporaryDirectory() as tmp:
            base=Path(tmp)
            fonte=base/"fonte.geojson"
            fonte.write_text(json.dumps({"type":"FeatureCollection","features":[
                {"type":"Feature","geometry":mapping(g),"properties":{
                    "id_incendio":123,"data":f"2020-01-0{i+1}","rank":1}}
                for i,g in enumerate([box(-56,-17,-55.99,-16.99),box(-56,-17,-55.98,-16.99)])]}))
            with patch("burngeoflow.analises.regioes_moveis.reproduzir_rastreamento",
                       side_effect=AssertionError("não deve invocar legado")):
                pub=exportar(fonte,base/"123",123).parent
            meta=json.loads((pub/"manifesto.json").read_text())
            with (pub/"serie.csv").open() as f:
                rows=list(csv.DictReader(f))
            shutil.rmtree(pub/ip.VERSAO)
            original=ip.calcular
            def mutar(*args):
                doc=original(*args)
                with (pub/"P1_componentes_123.geojson").open("ab") as f:
                    f.write(b"\n")
                return doc
            with patch.object(ip,"calcular",side_effect=mutar):
                with self.assertRaisesRegex(ValueError,"Fonte alterada.*sha256_p1"):
                    ip.obter(pub,123,meta,rows)
            self.assertFalse((pub/ip.VERSAO).exists())
