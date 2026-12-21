import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import shutil

import shapely
from shapely.geometry import box, mapping

from burngeoflow.analises import indicadores_patches as ip
from burngeoflow.analises.retomada import Retomada
from burngeoflow.processamento.metodologia_v2 import _retroceder, ErroMetodologia
from burngeoflow.processamento.patches import exportar
from burngeoflow.processamento.leitura import feicoes
from scripts.conferir_aquisicao_gravada import hash_json_linha
from scripts.comparar_publicacoes_retro import comparar


class HomologacaoRetro(unittest.TestCase):
    def test_desempate_independe_ordem_e_orientacao(self):
        a, b = box(0, 0, 1, 2), box(3, 0, 4, 2)

        def escolher(gs):
            grupos = {
                "2020-01-01": [dict(geometria=g, area_m2=g.area) for g in gs],
                "2020-01-02": [dict(geometria=box(0, 0, 4, 2), area_m2=8)],
            }
            trilha, empates = _retroceder(grupos, desempate_canonico=True)
            self.assertEqual(empates[0]["criterio"], "sha256_wkb_normalizado_v1")
            self.assertEqual(len(empates[0]["candidatos"]), 2)
            self.assertEqual(trilha[0]["metodo"], "empate_residual_canonico")
            return trilha[0]["item"]["geometria"]

        self.assertTrue(escolher([a, b]).equals(escolher([shapely.reverse(b), a])))
        with self.assertRaisesRegex(ErroMetodologia, "duplicação"):
            escolher([a, a])

    def test_hash_linha_limitado_ao_final(self):
        with TemporaryDirectory() as tmp:
            f = Path(tmp) / "teste"
            f.write_bytes(b"{}\r\n")
            a = hash_json_linha(f)
            f.write_bytes(b"{}\n")
            self.assertEqual(hash_json_linha(f), a)
            f.write_bytes(b"{ }\n")
            self.assertNotEqual(hash_json_linha(f), a)

    def test_leitura_incremental_valida_colecao(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "p1"
            for data in (
                {"type": "Point", "features": []},
                {"type": "FeatureCollection", "features": [None]},
                {"type": "FeatureCollection", "features": {}},
            ):
                p.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    list(feicoes(p))
            p.write_text(
                json.dumps(
                    {
                        "features": [{"properties": {"rank": 1}}],
                        "type": "FeatureCollection",
                    }
                )
            )
            self.assertEqual(list(feicoes(p))[0]["properties"]["rank"], 1)

    def test_checkpoint_escopo_e_integridade(self):
        with TemporaryDirectory() as tmp:
            a = Retomada(tmp, {"p1": "a"}, 123, ip.VERSAO)
            b = Retomada(tmp, {"p1": "b"}, 123, ip.VERSAO)
            a.salvar("2020-01-02", ["resultado"])
            self.assertIsNone(b.obter("2020-01-02"))
            self.assertEqual(a.obter("2020-01-02"), ["resultado"])
            f = a.pasta / "2020-01-02.json"
            f.write_bytes(f.read_bytes().replace(b"resultado", b"adulterado"))
            with self.assertRaisesRegex(ValueError, "Checkpoint inválido"):
                a.obter("2020-01-02")

    def test_interrupcao_apos_primeiro_intervalo(self):
        with TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            origem = pasta / "p1.geojson"
            origem.write_text(
                json.dumps(
                    dict(
                        type="FeatureCollection",
                        features=[
                            dict(
                                type="Feature",
                                geometry=mapping(box(-56, -17, -56 + 0.01 * i, -16.99)),
                                properties=dict(
                                    rank=1, id_incendio=123, data=f"2020-01-0{i}"
                                ),
                            )
                            for i in (1, 2, 3)
                        ],
                    )
                )
            )
            pub = exportar(origem, pasta / "123", 123).parent
            original = (pub / ip.VERSAO / "indicadores.json").read_bytes()
            comparacao = comparar(pub, pub, 123)
            self.assertEqual(comparacao["contagens"]["P2"], 3)
            self.assertEqual(comparacao["diferencas"], {})
            alterada = pasta / "alterada"
            shutil.copytree(pub, alterada)
            p2 = alterada / "P2_regiao_movel_123.geojson"
            dados = json.loads(p2.read_bytes())
            dados["features"][1]["properties"]["rank_global"] = 2
            p2.write_text(json.dumps(dados))
            with self.assertRaisesRegex(ValueError, "rank_global"):
                comparar(pub, alterada, 123)
            shutil.rmtree(pub / ip.VERSAO)
            meta = json.loads((pub / "manifesto.json").read_bytes())
            with (pub / "serie.csv").open() as f:
                rows = list(csv.DictReader(f))
            calc = ip.calcular_incremento

            def falhar(*args, **kwargs):
                if kwargs["dia1"] == "2020-01-03":
                    raise ValueError("interromper")
                return calc(*args, **kwargs)

            with patch.object(ip, "calcular_incremento", side_effect=falhar):
                with self.assertRaisesRegex(ValueError, "interromper"):
                    ip.obter(pub, 123, meta, rows)
            falha = json.loads(
                next((pub / ".retomada").glob("*/falha.json")).read_bytes()
            )
            self.assertEqual(falha["data"], "2020-01-03")
            self.assertFalse((pub / ip.VERSAO).exists())
            with (
                patch.object(ip, "analisar", side_effect=AssertionError("TR repetida")),
                patch.object(ip, "calcular_incremento", wraps=calc) as medir,
            ):
                ip.obter(pub, 123, meta, rows)
                self.assertEqual(medir.call_count, 1)
            self.assertEqual(
                original, (pub / ip.VERSAO / "indicadores.json").read_bytes()
            )
            with (pub / "P1_componentes_123.geojson").open("ab") as f:
                f.write(b" ")
            with self.assertRaisesRegex(ValueError, "Fonte alterada"):
                ip.obter(pub, 123, meta, rows)
