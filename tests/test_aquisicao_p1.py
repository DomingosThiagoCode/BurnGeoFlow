"""Regressões offline: nenhuma operação P2 na aquisição de patches."""
from copy import deepcopy
from datetime import date, timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from burngeoflow.aquisicao import earth_engine as gee
from test_exportacao_batch import dados_fake, fake_gee


class Num(float):
    def add(self, x): return Num(self + x)
    def subtract(self, x): return Num(self - x)
    def multiply(self, x): return Num(self * x)
    def divide(self, x): return Num(self / x)
    def eq(self, x): return self == x
    def getInfo(self): return int(self)


class Lista(list):
    def distinct(self): return Lista(dict.fromkeys(self))
    def sort(self): return Lista(sorted(self))
    def size(self): return Num(len(self))
    def get(self, i): return self[int(i)]
    def map(self, f): return Lista(f(x) for x in self)
    def slice(self, i): return Lista(self[i:])
    def cat(self, other): return Lista([*self, *other])
    def iterate(self, f, val):
        for x in self:
            val = f(x, val)
        return val
    @staticmethod
    def sequence(a, b): return Lista(range(int(a), int(b) + 1))


class Geom:
    # Geometria simbólica: células unitárias (km²). O teste verifica o
    # grafo acumulado, não pretende reproduzir a geometria esférica do GEE.
    def __init__(self, cells): self.cells = set(cells)
    def union(self, other, erro): return Geom(self.cells | other.cells)
    def dissolve(self, erro): return self
    def geometries(self): return Lista([self])
    def area(self, erro): return Num(len(self.cells) * 1e6)
    def intersection(self, *args): raise AssertionError("P2 não deve ser calculado")
    def distance(self, *args): raise AssertionError("P2 não deve ser calculado")


class Feature:
    def __init__(self, geom, props): self.geom, self.props = geom, dict(props)
    def geometry(self): return self.geom
    def get(self, key): return self.props[key]
    def set(self, props):
        if {"rank_global", "metodo_continuidade", "overlap_prev_km2"} & props.keys():
            raise AssertionError("Atributos P2 no grafo de aquisição P1")
        return Feature(self.geom, {**self.props, **props})


class Collection:
    def __init__(self, rows): self.rows = list(rows)
    def aggregate_array(self, key): return Lista(f.get(key) for f in self.rows)
    def aggregate_sum(self, key): return Num(sum(f.get(key) for f in self.rows))
    def size(self): return Num(len(self.rows))
    def sort(self, key, asc=True): return Collection(sorted(self.rows, key=lambda f: f.get(key), reverse=not asc))
    def toList(self, n): return Lista(self.rows[:int(n)])
    def map(self, f): return Collection(f(x) for x in self.rows)
    def filter(self, pred):
        key, val = pred
        if key != "IDate":
            raise AssertionError("O seletor progressivo não deve ser chamado")
        return Collection(x for x in self.rows if x.get(key) == val)
    def geometry(self): return Geom(set().union(*(x.geom.cells for x in self.rows)))


class TestGrafoP1(unittest.TestCase):
    def test_grafo_acumulado_sem_rastreamento_progressivo(self):
        estados = []
        def dictionary(state):
            self.assertEqual(set(state), {"geom_acumulada", "lista_componentes"})
            estados.append(state)
            return state
        ee = SimpleNamespace(
            List=Lista, Number=Num, Dictionary=dictionary, Geometry=lambda g: g,
            Feature=lambda *args: args[0] if len(args)==1 else Feature(*args),
            FeatureCollection=Collection,
            Filter=SimpleNamespace(eq=lambda k,v: (k,v)),
            Date=lambda n: SimpleNamespace(format=lambda _: (date(2020,1,1)+timedelta(days=int(n))).isoformat()),
        )
        evento = Collection([
            Feature(Geom([1]), {"IDate": 0}),
            Feature(Geom([2]), {"IDate": 0}),
            Feature(Geom([2,3]), {"IDate": 2}),
        ])
        p1, p2, n = gee.construir_produtos(ee, evento, 123, 2020, somente_p1=True)
        self.assertIsNone(p2)
        self.assertEqual(n, 2)
        self.assertEqual([f.get("area_km2") for f in p1.rows], [2, 3])
        self.assertEqual([f.get("data") for f in p1.rows], ["2020-01-01", "2020-01-03"])
        self.assertTrue(estados)


def amostra(n):
    fc, _ = dados_fake()
    modelo = fc["features"][0]
    fc["features"] = [
        {**deepcopy(modelo), "properties": {
            **deepcopy(modelo["properties"]),
            "data": (date(2020,1,1)+timedelta(days=i)).isoformat(),
        }} for i in range(n)
    ]
    return fc


class TestAquisicaoP1(unittest.TestCase):
    def test_interativo_lote_e_fallback_so_p1(self):
        for modo, n, timeout in [("interativo", 1, False), ("auto", 20, False), ("auto", 2, True)]:
            with self.subTest(modo=modo, n=n, timeout=timeout), TemporaryDirectory() as temp:
                ee, _ = fake_gee()
                fc = amostra(n)
                ee.data.computeFeatures = Mock(side_effect=(
                    [TimeoutError("Computation timed out"), fc] if timeout else [fc]
                ))
                pasta = Path(temp)
                with patch.object(gee, "localizar_evento", return_value=("evento",2020,n)), \
                     patch.object(gee, "construir_produtos", return_value=("expr-p1",None,n)) as construir, \
                     patch.object(gee, "preparar_p2_exportacao", side_effect=AssertionError("P2 remoto")) as preparar:
                    p1, p2, meta = gee.adquirir(
                        24340828, pasta, ano=2020, projeto="meu-projeto-gee",
                        ee_modulo=ee, modo_gee=modo, somente_p1=True, informar=lambda _: None,
                    )
                self.assertTrue(construir.call_args.kwargs["somente_p1"])
                preparar.assert_not_called()
                self.assertTrue(p1.is_file())
                self.assertIsNone(p2)
                self.assertEqual(meta["datas"], n)
                self.assertNotIn("regioes_p2", meta)
                self.assertFalse(list(pasta.rglob("*P2*")))
                self.assertEqual(ee.data.computeFeatures.call_count, 2 if timeout else 1)
                if timeout or n>=20:
                    ee.batch.Export.table.toAsset.assert_called_once()
                    self.assertEqual(ee.batch.Export.table.toAsset.call_args.kwargs["collection"], "expr-p1")
                    ee.data.deleteAsset.assert_called_once()
                    check = json.loads(next(pasta.rglob("estado_batch_p1_*.json")).read_text())
                    self.assertEqual(set(check["tarefas"]), {"P1"})
                else:
                    ee.batch.Export.table.toAsset.assert_not_called()
                    ee.data.deleteAsset.assert_not_called()

    def test_data_ausente_bloqueada_antes_de_publicacao(self):
        with TemporaryDirectory() as temp:
            pasta = Path(temp)
            with self.assertRaisesRegex(gee.ErroAquisicao, "esperadas 2"):
                gee.preparar_e_publicar(pasta,24340828,amostra(1),datas_esperadas=2,informar=lambda _:None)
            bruto, _, _ = gee.pastas_brutas(pasta,24340828)
            self.assertTrue(bruto.is_file())
            self.assertFalse((pasta/bruto.name).exists())

    def test_brutos_p1_assinado_sem_p2_e_preservacao_historica(self):
        with TemporaryDirectory() as temp:
            pasta = Path(temp)
            p1, p2 = dados_fake()
            _, _, _, _ = gee.preparar_e_publicar(pasta,24340828,p1,p2,informar=lambda _:None)
            bruto, p2_bruto, diag = gee.pastas_brutas(pasta,24340828)
            diag_antes = diag.read_bytes()
            p2_bruto.unlink()  # P1 histórico deve ser suficiente.
            a,b,meta = gee.reprocessar_brutos(24340828,pasta,somente_p1=True,informar=lambda _:None)
            self.assertTrue(a.is_file())
            self.assertIsNone(b)
            self.assertEqual(diag.read_bytes(),diag_antes)
            self.assertFalse(p2_bruto.exists())
            novo = Path(meta["diagnostico"])
            self.assertEqual(set(json.loads(novo.read_text())["geojsons_brutos"]),{"P1"})
            bruto.write_bytes(bruto.read_bytes()+b"\n")
            with self.assertRaisesRegex(gee.ErroAquisicao, "Proveniência divergente"):
                gee.reprocessar_brutos(24340828,pasta,somente_p1=True,informar=lambda _:None)
