"""Avalia a estabilidade da segmentação P1 em uma grade explícita de cenários."""

from argparse import ArgumentParser
import json
from pathlib import Path

from scripts.comparar_bic_p1 import executar

CENARIOS = {"A": (7, 0, 2), "B": (5, 7, 2), "C": (9, 14, 2), "D": (7, 0, 1)}


def sensibilidade(publicacao):
    linhas = []
    assinatura = None
    for nome, (minimo, dias, quebras) in CENARIOS.items():
        for rho in (0.0, 0.5, 0.9):
            r = executar(
                publicacao,
                min_observacoes=minimo,
                min_dias=dias,
                max_quebras=quebras,
                rho_diario=rho,
            )
            ident = (r["id_incendio"], r["sha256_serie"])
            if assinatura and assinatura != ident:
                raise ValueError("A série mudou durante a comparação")
            assinatura = ident
            c = r["selecionado"]
            linhas.append(
                dict(
                    cenario=nome,
                    rho_diario=rho,
                    status=r["status"],
                    familia=c["familia"] if c else None,
                    quebras=c["quebras"] if c else None,
                    candidatos=r.get("numero_candidatos", 0),
                    delta_bic_nulo=r.get("diferenca_bic_modelo_nulo"),
                    cruza_fase_p2=sum(t["cruza_quebra"] for t in r["alinhamento_p2"])
                    if c
                    else None,
                )
            )
    # Só comparamos A/B/C entre si. D limita por construção o número de quebras.
    principais = [r for r in linhas if r["cenario"] != "D"]
    definidos = [
        r for r in principais if r["quebras"] is not None and r["candidatos"] > 1
    ]
    if len(definidos) != len(principais):
        estado = "cobertura_insuficiente"
    elif len({tuple(r["quebras"]) for r in definidos}) > 1:
        estado = "datas_sensiveis"
    elif not definidos[0]["quebras"]:
        estado = "sem_quebras_nos_cenarios"
    elif len({r["familia"] for r in definidos}) > 1:
        estado = "datas_estaveis_familia_sensivel"
    else:
        estado = "datas_e_familia_estaveis"
    return dict(
        id_incendio=assinatura[0],
        sha256_serie=assinatura[1],
        estado=estado,
        cenarios=linhas,
        validacao_externa=False,
    )


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("publicacao", type=Path)
    print(
        json.dumps(sensibilidade(ap.parse_args().publicacao), indent=2, allow_nan=False)
    )
