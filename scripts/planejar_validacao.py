"""Seleção reprodutível de candidatos E5 sem acesso aos desfechos nem ao GEE."""

from argparse import ArgumentParser
from collections import defaultdict
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from burngeoflow.aquisicao.catalogo import validar_eventos, ASSET

DESENVOLVIMENTO = {
    24194371,
    24194951,
    24340828,
    24478568,
    24612885,
    24613294,
    24777162,
    24777166,
}
VERSAO = "pantanal-2020-piloto-1"
AOI = "b43181807cd87f68419b3334dff09258b4d417b78d467a4ea3666b1d751cdcf8"
ESTRATOS = ("1", "2-7", "8-30", "31+")


def estrato(dias):
    if dias == 1:
        return "1"
    if dias <= 7:
        return "2-7"
    if dias <= 30:
        return "8-30"
    return "31+"


def plano(doc, excluir=()):
    if (
        doc.get("fonte") != ASSET
        or doc.get("aoi_sha256") != AOI
        or (doc.get("inicio_efetivo"), doc.get("fim_efetivo"))
        != ("2020-01-01", "2020-12-31")
        or doc.get("regra") != "intersecao_AOI_IDate_UTC"
    ):
        raise ValueError("Universo diferente do Pantanal 2020")
    eventos = doc["eventos"]
    validar_eventos(eventos, date(2020, 1, 1), date(2020, 12, 31))
    if not eventos or any("datas_distintas" not in r for r in eventos):
        raise ValueError("Catálogo sem calendário completo")
    digest = sha256(json.dumps(eventos, sort_keys=True).encode()).hexdigest()
    if doc.get("eventos_sha256", digest) != digest:
        raise ValueError("SHA-256 do catálogo divergente")
    grupos = defaultdict(list)
    vetados = DESENVOLVIMENTO.union(excluir)
    for r in eventos:
        if r["id"] not in vetados:
            grupos[estrato(r["datas_distintas"])].append(r)

    def prioridade(r):
        return sha256(f"{VERSAO}/{r['ano']}/{r['id']}".encode()).hexdigest()

    saida = []
    for k in ESTRATOS:
        ordenados = sorted(grupos[k], key=prioridade)
        for i, r in enumerate(ordenados[:3], 1):
            saida.append(
                dict(
                    rodada=i,
                    estrato=k,
                    id=r["id"],
                    ano=r["ano"],
                    datas_aoi=r["datas_distintas"],
                    registros_aoi=r["registros_na_aoi"],
                )
            )
    return dict(
        versao=VERSAO,
        base=ASSET,
        aoi=AOI,
        consulta_utc=doc["consultado_utc"],
        eventos_sha256=digest,
        n_catalogo=len(eventos),
        vetados=sorted(vetados),
        elegiveis={k: len(grupos[k]) for k in ESTRATOS},
        candidatos=sorted(saida, key=lambda d: d["rodada"]),
        execucoes_iniciadas=0,
        validacao_confirmatoria=False,
    )


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("catalogo", type=Path)
    ap.add_argument("--excluir", nargs="*", type=int, default=[])
    args = ap.parse_args()
    print(
        json.dumps(
            plano(json.loads(args.catalogo.read_bytes()), args.excluir), indent=2
        )
    )
