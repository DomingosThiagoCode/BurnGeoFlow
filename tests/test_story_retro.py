"""A visualização usa o calendário publicado, sem acesso a etapas antigas."""
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from shapely.geometry import box, mapping
from burngeoflow.processamento.patches import exportar
from scripts.gerar_story_retro import gerar


class StoryRetroTests(unittest.TestCase):
    def test_p2_ausente_antes_da_linhagem_e_fontes_preservadas(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            id_=111
            a,b=box(-56,-17,-55.99,-16.99),box(-55,-17,-54.98,-16.98)
            c=box(-55,-17,-54.97,-16.97)
            f=root/"p1.geojson"
            f.write_text(json.dumps({"type":"FeatureCollection","features":[
                {"type":"Feature","geometry":mapping(g),"properties":{"id_incendio":id_,"data":day,"rank":rank}}
                for day,gs in [("2020-01-01",[a]),("2020-01-02",[a,b]),("2020-01-03",[a,c])]
                for rank,g in enumerate(gs,1)]}))
            pasta=exportar(f,root/str(id_),id_).parent
            fontes=[p for p in pasta.iterdir() if p.is_file()]
            antes={p:sha256(p.read_bytes()).hexdigest() for p in fontes}
            story=gerar(pasta)
            self.assertEqual(story["metodologia"],"patches-retro-1")
            self.assertFalse(story["validacao_externa"])
            self.assertEqual(len(story["frames"]),3)
            self.assertIsNone(story["frames"][0]["p2_km2"])
            self.assertEqual(story["frames"][0]["p2"],"")
            self.assertEqual(story["frames"][0]["tr"],{})
            self.assertEqual(story["frames"][1]["igt"],"")
            self.assertTrue(story["frames"][2]["igt"].startswith("M"))
            self.assertEqual(story["frames"][-1]["rank_p2"],1)
            self.assertEqual(antes,{p:sha256(p.read_bytes()).hexdigest() for p in fontes})
            (pasta/"serie.csv").write_bytes((pasta/"serie.csv").read_bytes()+b"\n")
            with self.assertRaises(ValueError): gerar(pasta)
