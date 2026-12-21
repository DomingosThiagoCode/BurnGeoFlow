"""Integração da exportação atual com o Atlas, sem rede/GEE."""
from hashlib import sha256
import shutil
import zipfile
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from shapely.geometry import box, mapping, Polygon

from backend.app.main import criar_app
from burngeoflow.processamento.patches import exportar
from burngeoflow.analises.indicadores_patches import VERSAO


def publicar(base, id_, grupos):
    entrada = base / f"fonte_{id_}.geojson"
    entrada.write_text(json.dumps({
        "type":"FeatureCollection",
        "features":[{"type":"Feature","geometry":mapping(g),
                     "properties":{"id_incendio":id_,"data":f"2020-01-0{i+1}","rank":r}}
                    for i, geoms in enumerate(grupos)
                    for r,g in enumerate(geoms,1)]
    }), encoding="utf8")
    return exportar(entrada, base/str(id_), id_).parent


class TestAtlasPatches(unittest.TestCase):
    def test_reparo_com_area_estavel_tambem_exige_revisao(self):
        with TemporaryDirectory() as tmp:
            base=Path(tmp)
            pasta=publicar(base,118,[[box(-56,-17,-55.99,-16.99)]])
            arq=pasta/VERSAO/"indicadores.json"
            doc=json.loads(arq.read_bytes())
            doc["metricas_patch"][0].update(reparo_projecao=True,diferenca_reparo_m2=0.0)
            arq.write_text(json.dumps(doc),encoding="utf8")
            with TestClient(criar_app(dados_dir=base)) as client:
                r=client.get("/api/events/118/overview")
                self.assertEqual(r.status_code,200,r.text)
                self.assertEqual(r.json()["status_cientifico"],"indicadores_calculados_revisao")
                self.assertIn("Mesmo com área estável",r.json()["observacao"])

    def test_diagnostico_atual_sem_ler_ou_recalcular_legado(self):
        with TemporaryDirectory() as tmp:
            base=Path(tmp)
            pasta=publicar(base,108,[[box(-56,-17,-55.99,-16.99)]])
            url="/api/events/108/pipeline-status"
            with TestClient(criar_app(dados_dir=base)) as client, patch(
                "backend.app.services.estado_pipeline._inspecionar_legado", side_effect=AssertionError("legado")
            ), patch("burngeoflow.analises.indicadores_patches.obter", side_effect=AssertionError("recalculo")):
                r=client.get(url)
                self.assertEqual(r.status_code,200,r.text)
                pub=r.json()["publicacao_atual"]
                self.assertEqual(pub["estado"],"disponivel")
                self.assertEqual(pub["estado_indicadores"],"disponivel")
                self.assertEqual(pub["datas_p2"],1)
                self.assertEqual(pub["exportacao_id"],pasta.name)
                self.assertEqual(pub["resumo_p1"]["componentes"],1)
                self.assertGreater(pub["resumo_p1"]["area_km2"],0)
                self.assertFalse(pub["linhagem_ambigua"])
                self.assertFalse(pub["validacao_externa"])
                shutil.rmtree(pasta/VERSAO)
                self.assertEqual(client.get(url).json()["publicacao_atual"]["estado_indicadores"],"pendente")
                self.assertFalse((pasta/VERSAO).exists())
                p1=pasta/"P1_componentes_108.geojson"
                p1.write_bytes(p1.read_bytes()+b" ")
                self.assertEqual(client.get(url).json()["publicacao_atual"]["estado"],"inconsistente")

    def test_publicacao_incompleta_nao_cai_no_historico_ou_antiga(self):
        with TemporaryDirectory() as tmp:
            base=Path(tmp)
            a=box(-56,-17,-55.99,-16.99)
            anterior=publicar(base,109,[[a]])
            atual=publicar(base,109,[[a],[a]])
            import os
            os.utime(atual/"manifesto.json",ns=(10**18,2*10**18))
            (atual/"P2_regiao_movel_109.geojson").unlink()
            with TestClient(criar_app(dados_dir=base)) as client:
                self.assertEqual(client.get("/api/events/109/overview").status_code,409)
                p=client.get("/api/events/109/pipeline-status").json()["publicacao_atual"]
                self.assertEqual(p["exportacao_id"],atual.name)
                self.assertEqual(p["estado"],"inconsistente")
                self.assertTrue((anterior/"P2_regiao_movel_109.geojson").exists())
                self.assertFalse(client.get("/api/events/109/estado-local").json()["processado"])

    def test_serie_sem_hash_e_sem_zip_nao_aceita_proveniencia_incompleta(self):
        with TemporaryDirectory() as tmp:
            base=Path(tmp)
            pasta=publicar(base,110,[[box(-56,-17,-55.99,-16.99)]])
            m=pasta/"manifesto.json"
            meta=json.loads(m.read_text())
            del meta["sha256_serie"]
            m.write_text(json.dumps(meta))
            (pasta/"BurnGeoFlow_110.zip").unlink()
            with TestClient(criar_app(dados_dir=base)) as client:
                self.assertFalse(client.get("/api/events/110/estado-local").json()["processado"])
                self.assertEqual(client.get("/api/events/110/series").status_code,409)
                self.assertEqual(client.get("/api/events/110/pipeline-status").json()["publicacao_atual"]["estado"],"inconsistente")

    def test_eventos_ja_exportados_aparecem_sem_analise_legada(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            a = box(-56,-17,-55.99,-16.99)
            b = box(-55,-17,-54.95,-16.95)
            unico = publicar(base, 101, [[a]])
            outro = publicar(base, 102, [[a], [a,b]])
            # Resultados históricos incompatíveis não devem ser lidos.
            etapa = base/"102"/"resultados"/"etapa5"
            etapa.mkdir(parents=True)
            (etapa/"serie_diaria_integrada_102.csv").write_text("data,id_incendio\n2022-12-01,999\n")
            with TestClient(criar_app(dados_dir=base)) as client:
                self.assertEqual([e["id_incendio"] for e in client.get("/api/events").json()],[101,102])
                for id_, pasta, n in [(101,unico,1),(102,outro,2)]:
                    prefix=f"/api/events/{id_}"
                    r=client.get(prefix+"/overview")
                    self.assertEqual(r.status_code,200,r.text)
                    m=r.json()
                    self.assertEqual(m["metodologia"],"patches-retro-1")
                    self.assertEqual(m["exportacao_id"],pasta.name)
                    self.assertEqual(m["total_datas"],n)
                    self.assertEqual(m["datas_p2"],1)
                    self.assertEqual(m["status_cientifico"],"indicadores_calculados")
                    analise = client.get(prefix+"/analysis").json()
                    self.assertTrue(analise["disponivel"])
                    self.assertEqual(len(analise["pontos"]),5)
                    self.assertEqual(analise["segmentos"],[])
                    self.assertEqual(analise["indicadores"],[])
                    trans = client.get(prefix+"/transitions").json()
                    self.assertEqual(len(trans),n-1)
                    if trans:
                        self.assertIsNone(trans[0].get("tr_azimute_centroide_graus"))
                        self.assertEqual(trans[0]["eventos_surgimento_sem_sobreposicao"],"1")
                    serie=client.get(prefix+"/series").json()
                    self.assertEqual(len(serie),n)
                    self.assertEqual(serie[-1]["rank_p2"],"1")
                    self.assertGreater(float(serie[-1]["p2_indice_forma"]),0)
                    self.assertGreater(float(serie[-1]["p2_perimetro_laea_km"]),0)
                    self.assertIsNone(serie[0]["jaccard_geometrico"])
                    self.assertEqual(client.get(prefix+f"/dates/{m['datas'][-1]}").status_code,200)
                    self.assertEqual(client.get(prefix+"/downloads/series.csv").content,
                                     (pasta/VERSAO/"serie.csv").read_bytes())
                    for dia in m["datas"]:
                        for layer in ("p1","p2"):
                            r=client.get(prefix+f"/dates/{dia}/geometry",params={"layer":layer})
                            self.assertEqual(r.status_code,200,r.text)
                            self.assertEqual(len(r.json()["features"]),
                                (0 if layer=="p2" and id_==102 and dia==m["datas"][0] else
                                 2 if layer=="p1" and id_==102 and dia==m["datas"][-1] else 1))
                # Corrupção não pode causar fallback silencioso ao produto histórico.
                p=outro/"serie.csv"
                p.write_bytes(p.read_bytes()+b"\n")
                self.assertEqual(client.get("/api/events/102/series").status_code,409)

    def test_exportacao_anterior_sem_hash_serie_e_zip_preservado(self):
        with TemporaryDirectory() as tmp:
            base=Path(tmp)
            pasta=publicar(base, 103, [[box(-56,-17,-55.99,-16.99)]])
            m=pasta/"manifesto.json"
            meta=json.loads(m.read_text())
            meta.pop("sha256_serie")
            m.write_text(json.dumps(meta),encoding="utf8")
            # Simula pacote antigo, sem os novos indicadores auxiliares.
            shutil.rmtree(pasta/VERSAO)
            # Um pacote produzido na versão anterior mantém a série no ZIP.
            with TestClient(criar_app(dados_dir=base)) as client:
                self.assertEqual(client.get("/api/events/103/series").status_code,200)
                self.assertTrue((pasta/VERSAO/"serie.csv").is_file())
                p=pasta/"serie.csv"
                p.write_bytes(p.read_bytes()+b"\n")
                self.assertEqual(client.get("/api/events/103/series").status_code,409)

    def test_recalculo_preserva_cache_anterior_sem_readquirir(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            a, b = box(-56,-17,-55.99,-16.99), box(-56,-17,-55.98,-16.98)
            pasta = publicar(base, 107, [[a], [b]])
            p1 = pasta/"P1_componentes_107.geojson"
            p2 = pasta/"P2_regiao_movel_107.geojson"
            serie = pasta/"serie.csv"
            hashes = [sha256(f.read_bytes()).hexdigest() for f in (p1, p2, serie)]
            anterior = pasta/"indicadores-retro-2"
            anterior.mkdir()
            legado = anterior/"indicadores.json"
            legado.write_text('{"versao":"indicadores-retro-2","marcador":"preservar"}',
                              encoding="utf8")
            snapshot = legado.read_bytes()
            shutil.rmtree(pasta/VERSAO)
            with TestClient(criar_app(dados_dir=base)) as client:
                self.assertFalse(client.get("/api/events/107/estado-local").json()["processado"])
                self.assertEqual(client.get("/api/events/107/series").status_code, 200)
                self.assertTrue(client.get("/api/events/107/estado-local").json()["processado"])
                doc = json.loads((pasta/VERSAO/"indicadores.json").read_text())
                self.assertEqual(doc["versao"], VERSAO)
                self.assertEqual(len(doc["indicadores"]), 1)
            self.assertEqual(legado.read_bytes(), snapshot)
            self.assertEqual([sha256(f.read_bytes()).hexdigest() for f in (p1, p2, serie)], hashes)

    def test_fusao_indicadores_retro_e_zip(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            a = box(-56,-17,-55.99,-16.99)
            b = box(-55.98,-17,-55.96,-16.99)
            unido = box(-56,-17,-55.96,-16.99)
            pasta = publicar(base,104,[[a,b],[unido]])
            with zipfile.ZipFile(pasta/"BurnGeoFlow_104.zip") as z:
                self.assertIn(f"{VERSAO}/segmentos.csv",z.namelist())
                self.assertIsNone(z.testzip())
            doc=json.loads((pasta/VERSAO/"indicadores.json").read_text())
            t=doc["transicoes"][0]
            self.assertEqual(t["eventos_convergencia"],1)
            self.assertGreater(t["p2_incremento_ja_queimado_km2"],0)
            self.assertGreater(t["p2_incremento_nova_area_evento_km2"],0)
            self.assertEqual(len(doc["pontos"]),10)
            self.assertEqual(len(doc["segmentos"]),5)
            self.assertGreater(doc["indicadores"][0]["jaccard_geometrico"],0)
            self.assertIsNotNone(t["tr_azimute_centroide_graus"])
            self.assertIsNotNone(t["igt_azimute_ponderado_graus"])
            self.assertEqual(len(doc["vinculos"]),2)
 
    def test_reparo_de_anel_com_contato_pontual_auditado(self):
        with TemporaryDirectory() as tmp:
            base=Path(tmp)
            # Dois quadrados com vértice repetido, orientação consistente.
            g=Polygon([(0,0),(.01,0),(.01,.01),(0,.01),(0,0),
                       (-.01,0),(-.01,-.01),(0,-.01),(0,0)])
            self.assertFalse(g.is_valid)
            pasta=publicar(base,105,[[g]])
            meta=json.loads((pasta/"manifesto.json").read_text())
            self.assertEqual(len(meta["reparos_origem"]),1)
            self.assertLessEqual(meta["reparos_origem"][0]["diferenca_m2"],1)
            self.assertEqual(meta["datas_p2"],1)

    def test_residuos_sem_area_nao_sao_componentes_igt(self):
        from shapely.geometry import GeometryCollection, LineString
        from burngeoflow.analises.incrementos import partes_poligonais as incremento
        from burngeoflow.analises.tr_igt import partes_poligonais as reducao
        geom=GeometryCollection([box(0,0,1,1),LineString([(2,0),(2,1)])])
        for func in (incremento,reducao):
            self.assertEqual(len(func(geom,descartar_sem_area=True)),1)
            self.assertAlmostEqual(sum(p.area for p in func(geom,descartar_sem_area=True)),geom.area)
            with self.assertRaises(ValueError):
                func(geom)

    def test_estado_local_identifica_sem_recalcular(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            pasta = publicar(base, 106, [[box(-56,-17,-55.99,-16.99)]])
            url = "/api/events/106/estado-local"
            with TestClient(criar_app(dados_dir=base)) as client:
                self.assertTrue(client.get(url).json()["processado"])
                diretorio = pasta/VERSAO
                shutil.rmtree(diretorio)
                estado = client.get(url).json()
                self.assertFalse(estado["processado"])
                self.assertTrue(estado["patches"])
                self.assertFalse(diretorio.exists())
                self.assertFalse(client.get("/api/events/107/estado-local").json()["processado"])
                self.assertEqual(client.get("/api/events/106/series").status_code, 200)
                self.assertTrue(client.get(url).json()["processado"])
                serie = pasta/"serie.csv"
                serie.write_bytes(serie.read_bytes()+b"\n")
                self.assertFalse(client.get(url).json()["processado"])
