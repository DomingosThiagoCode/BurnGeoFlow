"""Integração da exportação atual com o Atlas, sem rede/GEE."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient
from shapely.geometry import box, mapping

from backend.app.main import criar_app
from burngeoflow.processamento.patches import exportar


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
                    self.assertEqual(client.get(prefix+"/analysis").json()["disponivel"],False)
                    self.assertEqual(client.get(prefix+"/transitions").json(),[])
                    serie=client.get(prefix+"/series").json()
                    self.assertEqual(len(serie),n)
                    self.assertEqual(serie[-1]["rank_p2"],"1")
                    self.assertEqual(client.get(prefix+"/downloads/series.csv").content,
                                     (pasta/"serie.csv").read_bytes())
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
            # Um pacote produzido na versão anterior mantém a série no ZIP.
            with TestClient(criar_app(dados_dir=base)) as client:
                self.assertEqual(client.get("/api/events/103/series").status_code,200)
                p=pasta/"serie.csv"
                p.write_bytes(p.read_bytes()+b"\n")
                self.assertEqual(client.get("/api/events/103/series").status_code,409)
