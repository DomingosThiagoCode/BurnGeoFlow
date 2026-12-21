"""Avaliação exploratória por evento. Não altera indicadores ou parâmetros do Atlas."""

import argparse
from collections import defaultdict
import json
from math import atan2, cos, degrees, hypot, log1p, radians, sin
from pathlib import Path
import numpy as np


def angulo(a, b):
    return abs((a - b + 180) % 360 - 180)


def resumo(valores):
    xs = list(valores)
    if not xs:
        return dict(n=0, mediana=None, p90=None, maximo=None)
    return dict(
        n=len(xs),
        mediana=float(np.median(xs)),
        p90=float(np.percentile(xs, 90)),
        maximo=float(max(xs)),
    )


def direcao(partes, *, minimo=0, uniforme=False):
    x = y = soma = 0
    for p in partes:
        if p["fracao_area_incremento"] < minimo:
            continue
        az = p["azimute_incremento_graus"]
        w = 1 if uniforme else p["area_km2"]
        soma += w
        if az is not None:
            x += w * sin(radians(az))
            y += w * cos(radians(az))
    # Mesma regra operacional de exibição do produto. Não preenche ausência com 0°.
    if not soma or hypot(x, y) / soma < 0.01:
        return None
    return degrees(atan2(x, y)) % 360


def blocos(linhas):
    """Reconstrói a concentração no bloco seguinte usando variáveis contemporâneas."""
    if len(linhas) < 24:
        return None
    a = np.asarray(linhas, float)
    if not np.isfinite(a).all():
        raise ValueError("Dados não finitos")
    erros = defaultdict(list)
    divisoes = []
    for teste in np.array_split(np.arange(len(a)), 4)[2:]:
        treino = a[: teste[0] - 1]
        y = treino[:, -1]
        divisoes.append([len(y), int(teste[0]), len(teste)])
        erros["media"].extend(abs(a[teste, -1] - y.mean()))
        for nome, fim in [("p1", 5), ("p1_representatividade", 6), ("com_tr", 8)]:
            x = treino[:, :fim]
            m = x.mean(axis=0)
            s = x.std(axis=0)
            s[s == 0] = 1
            z = (x - m) / s
            # Ridge com penalidade unitária fixa, sem penalizar o intercepto.
            beta = np.linalg.solve(z.T @ z + np.eye(fim), z.T @ (y - y.mean()))
            pred = y.mean() + (a[teste, :fim] - m) / s @ beta
            erros[nome].extend(abs(pred - a[teste, -1]))
    return dict(
        blocos=divisoes,
        n=len(erros["media"]),
        mae={k: float(np.mean(v)) for k, v in erros.items()},
    )


def avaliar(doc):
    if doc.get("versao") != "indicadores-retro-3":
        raise ValueError("Indicadores incompatíveis")
    serie = {r["data"]: r for r in doc["serie"]}
    observadas = list(serie)
    tx = doc["transicoes"]
    if (
        not observadas
        or observadas != sorted(observadas)
        or len(serie) != len(doc["serie"])
        or [(t["data_anterior"], t["data_atual"]) for t in tx]
        != list(zip(observadas, observadas[1:]))
    ):
        raise ValueError("Calendário incompatível")
    por_data = defaultdict(list)
    for p in doc["incrementos"]:
        por_data[p["data_atual"]].append(p)
    pares = []
    regressores = []
    faltas = 0
    sem_ganho = 0
    cortes = [0, 0.01, 0.05, 0.1, 0.25, 0.5]
    concentracoes = []
    for t in tx:
        dia = t["data_atual"]
        s = serie[dia]
        ant = serie[t["data_anterior"]]
        if not ant["rank_p2"] or not s["rank_p2"]:
            faltas += 1
            continue
        c = t["igt_concentracao_direcional"]
        az = t["igt_azimute_medio_ponderado_graus"]
        tr = t["tr_azimute_centroide_graus"]
        centro = t["igt_azimute_centroide_area_nova_graus"]
        partes = por_data[dia]
        if len(partes) != t["igt_num_componentes_novas"]:
            raise ValueError("Partes de incremento incompatíveis")
        if c is not None:
            concentracoes.append(c)
            regressores.append(
                [
                    log1p(float(ant["total_km2"])),
                    log1p(t["taxa_nova_evento_km2_dia"]),
                    log1p(float(s["patches"])),
                    s["dominancia_maior_pct"],
                    t["dias_intervalo"],
                    s["representatividade_p2_pct"],
                    log1p(t["tr_distancia_centroide_km"] / t["dias_intervalo"]),
                    s["delta_indice_forma"],
                    c,
                ]
            )
        elif t["igt_area_nova_km2"] == 0:
            sem_ganho += 1
        if None in (az, tr, centro):
            continue
        recalc = direcao(partes)
        if recalc is None or angulo(recalc, az) > 1e-8:
            raise ValueError(f"Direção das partes divergente em {dia}")
        pares.append(
            dict(
                data=dia,
                ponderada=angulo(tr, az),
                centro=angulo(tr, centro),
                convergencia=t["eventos_convergencia"] > 0,
                pesos_iguais=direcao(partes, uniforme=True),
                fracao_001=direcao(partes, minimo=0.001),
                fracao_01=direcao(partes, minimo=0.01),
                az=az,
            )
        )
    return dict(
        id=doc["id_incendio"],
        datas=len(serie),
        pares_p1=len(tx),
        sem_par_p2=faltas,
        pares_p2=len(tx) - faltas,
        sem_ganho=sem_ganho,
        tr_igt=resumo(p["ponderada"] for p in pares),
        tr_centro=resumo(p["centro"] for p in pares),
        maior_discordancia=max(pares, key=lambda p: p["ponderada"], default=None),
        convergencia_p1=resumo(p["ponderada"] for p in pares if p["convergencia"]),
        sem_convergencia_p1=resumo(
            p["ponderada"] for p in pares if not p["convergencia"]
        ),
        concentracao=resumo(concentracoes),
        acima_corte={
            str(c): sum(x > 0 and x >= c for x in concentracoes) for c in cortes
        },
        sensibilidade={
            k: resumo(angulo(p[k], p["az"]) for p in pares if p[k] is not None)
            for k in ("pesos_iguais", "fracao_001", "fracao_01")
        },
        concentracao_por_blocos=blocos(regressores),
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("arquivos", nargs="+", type=Path)
    resultados = [avaliar(json.loads(p.read_bytes())) for p in ap.parse_args().arquivos]
    if len({r["id"] for r in resultados}) != len(resultados):
        ap.error("ID repetido")
    print(
        json.dumps(sorted(resultados, key=lambda r: r["id"]), indent=2, allow_nan=False)
    )
