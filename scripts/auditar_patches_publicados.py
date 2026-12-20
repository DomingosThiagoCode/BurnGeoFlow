"""Auditoria offline de uma publicação patches-retro-1, sem reexecutar GEE.

python -m scripts.auditar_patches_publicados PUBLICACAO P1_ORIGEM

A topologia é verificada no espaço lon/lat publicado; a medida usa a mesma
integral WGS84 da exportação. As operações de cobertura, ancestralidade e
balanço são refeitas independentemente do exportador e do CSV. O resultado
não é uma validação externa nem uma autorização de novas tolerâncias.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import time
import zipfile

import ijson
import shapely as s
from shapely.geometry import shape

from burngeoflow.processamento.medida import area


def _sha(path):
    with path.open("rb") as f:
        return _sha_stream(f)


def _sha_stream(f):
    h = sha256()
    for chunk in iter(lambda: f.read(1024**2), b""):
        h.update(chunk)
    return h.hexdigest()


def _ler(path):
    grupos = defaultdict(list)
    with path.open("rb") as f:
        for feat in ijson.items(f, "features.item", use_float=True):
            props = feat["properties"]
            grupos[props["data"]].append((props, shape(feat["geometry"])))
    return dict(grupos)


def auditar(publicacao: Path, origem: Path):
    inicio = time.perf_counter()
    meta = json.loads((publicacao/"manifesto.json").read_text(encoding="utf8"))
    evento = meta["id_incendio"]
    if meta["versao"] != "patches-retro-1":
        raise ValueError("Publicação incompatível com esta auditoria")
    p1 = publicacao/f"P1_componentes_{evento}.geojson"
    p2 = publicacao/f"P2_regiao_movel_{evento}.geojson"
    serie = publicacao/"serie.csv"
    hashes = {k: _sha(f) for k, f in (("fonte", origem), ("p1", p1), ("p2", p2), ("serie", serie))}
    for k in ("fonte", "p1", "p2"):
        if hashes[k] != meta[f"sha256_{k}"]:
            raise ValueError(f"SHA-256 divergente: {k}")
    if meta.get("sha256_serie"):
        if hashes["serie"] != meta["sha256_serie"]:
            raise ValueError("SHA-256 divergente: série")
    else:
        with zipfile.ZipFile(publicacao/f"BurnGeoFlow_{evento}.zip") as z:
            if sha256(z.read("serie.csv")).hexdigest() != hashes["serie"]:
                raise ValueError("Série diverge do ZIP histórico")

    bruto, grupos, selecao = (_ler(p) for p in (origem, p1, p2))
    with serie.open(encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    dias = sorted(grupos)
    if sorted(bruto) != dias or [r["data"] for r in rows] != dias:
        raise ValueError("Calendário de P1 diverge da origem ou série")
    if sorted(selecao) != dias[-len(selecao):] or not selecao:
        raise ValueError("Calendário P2 não é um sufixo observado do P1")
    if any(len(x) != 1 for x in selecao.values()):
        raise ValueError("P2 tem mais de uma feição por data")
    if len(dias) != meta["datas_p1"] or len(selecao) != meta["datas_p2"]:
        raise ValueError("Calendário diverge do manifesto")

    falhas, empates, datas_invalidez_origem = [], [], []
    maximos = dict(cobertura_m2=0., particao_d005_m2=0., fechamento_m2=0.,
                   diferenca_csv_d005_m2=0., diferenca_ancestralidade_m2=0.)
    totais = dict(nova_km2=0., incorporada_km2=0., perda_km2=0.)
    anterior = None
    for dia, row in zip(dias, rows):
        registros = sorted(grupos[dia], key=lambda x: x[0]["rank"])
        geoms = [g for _,g in registros]
        if not all(g.is_valid and g.area > 0 for g in geoms):
            raise ValueError(f"{dia}: P1 publicado inválido")
        if [p["rank"] for p,_ in registros] != list(range(1, len(geoms)+1)):
            falhas.append({"data": dia, "contrato": "ranks_consecutivos"})
        medidas = area(geoms)
        if any(a < b for a,b in zip(medidas, medidas[1:])):
            falhas.append({"data": dia, "contrato": "ordenacao_area"})
        hits = s.STRtree(geoms).query(geoms, predicate="intersects")
        for i,j in zip(*hits):
            if i < j:
                falhas.append({"data": dia, "contrato": "componentes_distintos_intersectam",
                               "ranks": [int(i)+1, int(j)+1]})
        uniao = s.union_all(geoms)
        raw = [g for _,g in bruto[dia]]
        if all(g.is_valid for g in raw):
            cobertura = float(area(s.union_all(raw).symmetric_difference(uniao)))*1e6
            maximos["cobertura_m2"] = max(maximos["cobertura_m2"], cobertura)
        else:
            datas_invalidez_origem.append(dia)
        if int(row["patches"]) != len(geoms):
            falhas.append({"data": dia, "contrato": "contagem_csv"})
        if dia in selecao:
            props, atual = selecao[dia][0]
            rank = int(props["rank_global"])
            if not 1 <= rank <= len(geoms) or not row["rank_p2"] or int(row["rank_p2"]) != rank:
                raise ValueError(f"{dia}: rank P2 incompatível")
            esperado = geoms[rank-1]
            if not (atual.equals_exact(esperado, 0) or atual.equals(esperado)):
                falhas.append({"data": dia, "contrato": "P2_igual_P1"})
            if anterior:
                d0, geoms0, uniao0 = anterior
                candidatos = [(float(area(g.intersection(atual))), i+1) for i,g in enumerate(geoms0)]
                melhor = max(x[0] for x in candidatos)
                if d0 in selecao:
                    props0, antigo = selecao[d0][0]
                    r0 = int(props0["rank_global"])
                    score = candidatos[r0-1][0]
                    gap = (melhor-score)*1e6
                    maximos["diferenca_ancestralidade_m2"] = max(maximos["diferenca_ancestralidade_m2"], gap)
                    if score <= 0 or gap > 0:
                        falhas.append({"data": dia, "contrato": "ancestralidade", "residuo_m2": gap})
                    empatados = [r for a,r in candidatos if a == melhor and a > 0]
                    if len(empatados)>1:
                        # Não inventar uma aprovação do desempate residual D-004.
                        empates.append({"data": d0, "ranks": empatados, "selecionado": r0})
                    bruto_exp = atual.difference(antigo)
                    nova = float(area(atual.difference(uniao0)))
                    inc = float(area(bruto_exp.intersection(uniao0)))
                    perda = float(area(antigo.difference(atual)))
                    gross = float(area(bruto_exp))
                    maximos["particao_d005_m2"] = max(maximos["particao_d005_m2"], abs(gross-nova-inc)*1e6)
                    maximos["fechamento_m2"] = max(maximos["fechamento_m2"],
                        abs(gross-perda-float(area(atual))+float(area(antigo)))*1e6)
                    vals = (("nova_p2_km2", nova), ("incorporada_km2", inc), ("perda_p2_km2", perda))
                    maximos["diferenca_csv_d005_m2"] = max(maximos["diferenca_csv_d005_m2"],
                        *(abs(float(row[k])-v)*1e6 for k,v in vals))
                    totais["nova_km2"] += nova
                    totais["incorporada_km2"] += inc
                    totais["perda_km2"] += perda
                elif melhor > 0:
                    falhas.append({"data": dia, "contrato": "encerramento_sem_ancestral"})
        elif row["rank_p2"] or row["p2_km2"]:
            falhas.append({"data": dia, "contrato": "P2_ausente_csv"})
        anterior = dia, geoms, uniao
    if selecao[dias[-1]][0][0]["rank_global"] != 1:
        falhas.append({"data": dias[-1], "contrato": "dominante_final"})
    return dict(id_incendio=evento, hashes=hashes, datas_p1=len(dias), datas_p2=len(selecao),
                componentes_data=sum(map(len, grupos.values())), falhas=falhas, empates_para_revisao=empates,
                datas_invalidez_origem=datas_invalidez_origem, residuos_max_m2=maximos,
                totais_transicoes_p2=totais, segundos=time.perf_counter()-inicio, validacao_externa=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("publicacao", type=Path)
    p.add_argument("origem", type=Path)
    args = p.parse_args()
    print(json.dumps(auditar(args.publicacao, args.origem), indent=2, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
