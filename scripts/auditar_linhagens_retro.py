"""Confere o grafo temporal inteiro de uma publicação retrospectiva.

Uso: python -m scripts.auditar_linhagens_retro PUBLICACAO INDICADORES_JSON
Sem aquisição, usando as geometrias WGS84 publicadas e interseção positiva.
Não chama a implementação do grafo nem o índice espacial do pipeline.
As diferenças numéricas são reportadas, não convertidas em tolerância.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date
import json
from pathlib import Path
import time

import shapely as s

from burngeoflow.processamento.medida import area
from scripts.auditar_patches_publicados import _ler, _sha


def caixas_intersectam(a, b):
    return not (a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1])


def componentes_internos(g):
    """BFS sobre as partes poligonais, incluindo contato pontual."""
    partes = list(s.get_parts(g))
    caixas = [p.bounds for p in partes]
    restantes = set(range(len(partes)))
    grupos = 0
    while restantes:
        grupos += 1
        fila = [restantes.pop()]
        while fila:
            i = fila.pop()
            adj = [j for j in restantes
                   if caixas_intersectam(caixas[i], caixas[j]) and partes[i].intersects(partes[j])]
            fila.extend(adj)
            restantes.difference_update(adj)
    return grupos


def calcular_grafo(grupos):
    """Oráculo por pares de caixas sobrepostas, sem STRtree."""
    vinculos, transicoes = {}, {}
    residuos = dict(soma_filhos_excesso_m2=0., soma_pais_excesso_m2=0.,
                    soma_uniao_filhos_m2=0., soma_uniao_pais_m2=0.)
    candidatos = contatos = 0
    for d0, d1 in zip(sorted(grupos), sorted(grupos)[1:]):
        a, b = grupos[d0], grupos[d1]
        boxes_a = {r:g.bounds for r,g in a.items()}
        boxes_b = {r:g.bounds for r,g in b.items()}
        filhos, pais = defaultdict(list), defaultdict(list)
        for ra, ga in a.items():
            for rb, gb in b.items():
                if not caixas_intersectam(boxes_a[ra], boxes_b[rb]):
                    continue
                candidatos += 1
                if not ga.intersects(gb):
                    continue
                inter = ga.intersection(gb)
                medida = float(area(inter))
                if medida > 0:
                    vinculos[d0,d1,ra,rb] = medida
                    filhos[ra].append((inter,medida))
                    pais[rb].append((inter,medida))
                else:
                    contatos += 1
        for mapa, componentes, chave in ((filhos,a,"filhos"),(pais,b,"pais")):
            for rank, inters in mapa.items():
                soma = sum(x[1] for x in inters)
                uniao = float(area(s.union_all([x[0] for x in inters])))
                anterior = float(area(componentes[rank]))
                k = f"soma_{chave}_excesso_m2"
                residuos[k] = max(residuos[k], (soma-anterior)*1e6)
                k = f"soma_uniao_{chave}_m2"
                residuos[k] = max(residuos[k], abs(soma-uniao)*1e6)
        transicoes[d0,d1] = dict(
            dias_intervalo=(date.fromisoformat(d1)-date.fromisoformat(d0)).days,
            eventos_convergencia=sum(len(v)>1 for v in pais.values()),
            eventos_divisao=sum(len(v)>1 for v in filhos.values()),
            eventos_surgimento_sem_sobreposicao=len(b)-len(pais),
            eventos_desaparecimento=len(a)-len(filhos))
    return vinculos, transicoes, residuos, candidatos, contatos


def auditar(publicacao: Path, indicadores: Path):
    inicio = time.perf_counter()
    meta = json.loads((publicacao/"manifesto.json").read_text(encoding="utf8"))
    evento = meta["id_incendio"]
    p1 = publicacao/f"P1_componentes_{evento}.geojson"
    p2 = publicacao/f"P2_regiao_movel_{evento}.geojson"
    serie = publicacao/"serie.csv"
    hashes = {k: _sha(path) for k,path in (("sha256_p1",p1),("sha256_p2",p2),("sha256_serie",serie))}
    for chave, hash_ in hashes.items():
        if meta.get(chave) and meta[chave] != hash_:
            raise ValueError(f"Hash divergente: {chave}")
    doc = json.loads(indicadores.read_text(encoding="utf8"))
    if doc["id_incendio"] != evento:
        raise ValueError("ID dos indicadores diverge da publicação")
    if doc.get("assinatura") is not None and doc["assinatura"] != hashes:
        raise ValueError("Assinatura dos indicadores diverge da publicação")
    grupos = {}
    falhas = []
    for dia, regs in _ler(p1).items():
        grupos[dia] = {}
        for props, g in regs:
            r = int(props["rank"])
            if r in grupos[dia] or not g.is_valid or g.area <= 0:
                raise ValueError(f"{dia} rank {r}: P1 inválido ou duplicado")
            grupos[dia][r] = g
            n = componentes_internos(g)
            if n != 1:
                falhas.append(dict(contrato="conectividade_interna_P1",data=dia,rank=r,grupos=n))
    vinculos, trans, residuos, candidatos, contatos = calcular_grafo(grupos)
    observados = {}
    for r in doc["vinculos"]:
        k = (r["data_anterior"],r["data_atual"],r["rank_anterior"],r["rank_atual"])
        if k in observados:
            falhas.append(dict(contrato="vinculo_duplicado",chave=k))
        if r["id_incendio"] != evento or r["intersecao_km2"] <= 0:
            falhas.append(dict(contrato="vinculo_invalido",chave=k))
        observados[k] = r["intersecao_km2"]
    for k in sorted(vinculos.keys()-observados.keys()):
        falhas.append(dict(contrato="vinculo_ausente",chave=k))
    for k in sorted(observados.keys()-vinculos.keys()):
        falhas.append(dict(contrato="vinculo_indevido",chave=k))
    residuos["diferenca_area_vinculo_m2"] = max(
        (abs(vinculos[k]-observados[k])*1e6 for k in vinculos.keys() & observados.keys()),default=0.)
    trans_doc = {}
    for r in doc["transicoes"]:
        k = (r["data_anterior"],r["data_atual"])
        if k in trans_doc:
            falhas.append(dict(contrato="transicao_duplicada",chave=k))
        trans_doc[k] = r
    for k in sorted(trans.keys() ^ trans_doc.keys()):
        falhas.append(dict(contrato="calendario_transicoes",chave=k))
    for k in sorted(trans.keys() & trans_doc.keys()):
        for chave, v in trans[k].items():
            if v != trans_doc[k].get(chave):
                falhas.append(dict(contrato=chave,chave=k,esperado=v,observado=trans_doc[k].get(chave)))
    totais = Counter()
    for t in trans.values():
        totais.update({k:v for k,v in t.items() if k.startswith("eventos_")})
    return dict(id_incendio=evento, versao_indicadores=doc["versao"], hashes_publicacao=hashes,
                sha256_indicadores=_sha(indicadores), assinatura_indicadores_conferida=doc.get("assinatura") is not None,
                componentes_data=sum(map(len,grupos.values())), transicoes=len(trans),
                vinculos_positivos=len(vinculos), contatos_sem_area=contatos, pares_caixas=candidatos,
                totais_eventos=dict(totais), residuos_max_m2=residuos, falhas=falhas,
                segundos=time.perf_counter()-inicio, validacao_externa=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("publicacao",type=Path)
    p.add_argument("indicadores",type=Path)
    args=p.parse_args()
    doc=auditar(args.publicacao,args.indicadores)
    print(json.dumps(doc,indent=2,ensure_ascii=False,allow_nan=False))
    if doc["falhas"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
