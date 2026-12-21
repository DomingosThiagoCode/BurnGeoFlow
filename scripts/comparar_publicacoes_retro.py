"""Confronta duas publicações retrospectivas e os respectivos indicadores."""

import argparse
import csv
from itertools import zip_longest
import json
from math import isfinite
from pathlib import Path

from burngeoflow.processamento.leitura import feicoes


def comparar(a, b, evento, referencia=None):
    resultado = dict(id_incendio=evento, contagens={}, diferencas={}, maximos={})

    def delta(x, y, campo):
        if x == y and type(x) is type(y):
            return
        if type(x) in (int, float) and type(y) in (int, float):
            if not isfinite(x) or not isfinite(y):
                raise ValueError(f"Não finito em {campo}")
            if x == y:
                return
            diferenca = abs(x - y)
            if campo.endswith("_km2") and not campo.endswith("_por_km2"):
                campo = campo[:-4] + "_m2"
                diferenca *= 1e6
            resultado["maximos"][campo] = max(
                resultado["maximos"].get(campo, 0), diferenca
            )
        else:
            raise ValueError(f"Divergência categórica ou estrutural em {campo}")
        d = resultado["diferencas"]
        d[campo] = d.get(campo, 0) + 1

    def linhas(nome, xs, ys, geo=False):
        total = 0
        for i, (x, y) in enumerate(zip_longest(xs, ys), 1):
            if x is None or y is None:
                raise ValueError(f"Contagem divergente em {nome}")
            if geo:
                if x["geometry"] != y["geometry"]:
                    raise ValueError(f"Geometria divergente em {nome}, feição {i}")
                x, y = x["properties"], y["properties"]
            if x.keys() != y.keys():
                raise ValueError(f"Esquema divergente em {nome}, linha {i}")
            for k in x:
                u, v = x[k], y[k]
                if (
                    k.endswith("_km2")
                    and isinstance(u, str)
                    and u
                    and isinstance(v, str)
                    and v
                ):
                    u, v = float(u), float(v)
                if (
                    "rank" in k
                    or k
                    in (
                        "id_incendio",
                        "numero_componentes",
                        "patches",
                        "dias",
                        "ordem_temporal",
                        "eh_maior",
                    )
                ) and u != v:
                    raise ValueError(
                        f"Identificador ou contagem divergente em {nome}, {k}, linha {i}"
                    )
                delta(u, v, nome + "." + k)
            total = i
        if nome in ("P1", "P2", "serie_csv") and not total:
            raise ValueError(f"Produto vazio em {nome}")
        resultado["contagens"][nome] = total

    for nome, arquivo in (
        ("P1", f"P1_componentes_{evento}.geojson"),
        ("P2", f"P2_regiao_movel_{evento}.geojson"),
    ):
        linhas(nome, feicoes(a / arquivo), feicoes(b / arquivo), True)
    with (
        (a / "serie.csv").open(encoding="utf-8-sig", newline="") as f,
        (b / "serie.csv").open(encoding="utf-8-sig", newline="") as g,
    ):
        linhas("serie_csv", csv.DictReader(f), csv.DictReader(g))
    arquivo = Path("indicadores-retro-3/indicadores.json")
    antigo = json.loads((referencia or a / arquivo).read_bytes())
    novo = json.loads((b / arquivo).read_bytes())
    for doc in (antigo, novo):
        doc.pop("assinatura", None)
        if doc["versao"] != "indicadores-retro-3" or doc["id_incendio"] != evento:
            raise ValueError("Versão ou incêndio incorreto")
    if antigo.keys() != novo.keys():
        raise ValueError("Esquema de indicadores incompatível")
    for k, v in antigo.items():
        if isinstance(v, list):
            linhas(k, v, novo[k])
        elif k != "ambiente":
            delta(v, novo[k], k)
    resultado["mesmo_ambiente"] = antigo["ambiente"] == novo["ambiente"]
    return resultado


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("original", type=Path)
    ap.add_argument("regenerado", type=Path)
    ap.add_argument("evento", type=int)
    ap.add_argument(
        "--referencia",
        type=Path,
        help="JSON v3 calculado sobre as geometrias originais",
    )
    args = ap.parse_args()
    print(
        json.dumps(
            comparar(args.original, args.regenerado, args.evento, args.referencia),
            ensure_ascii=False,
            allow_nan=False,
        )
    )
