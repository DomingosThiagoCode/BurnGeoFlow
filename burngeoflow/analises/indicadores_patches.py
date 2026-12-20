"""Indicadores das geometrias publicadas pelo fluxo retrospectivo.

As áreas P1 e D-005 conservam a medida elipsoidal da exportação; TR/IGT e
descritores de forma utilizam a LAEA local já adotada nos módulos científicos.
Nenhuma rotina desta etapa seleciona novamente a linhagem P2.
"""
from collections import defaultdict
import csv
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import RLock

import pyproj
import shapely as s
from shapely.geometry import shape

from burngeoflow.analises.paisagem import carregar_p1, indice_forma_vetorial, projetar_patches
from burngeoflow.analises.regioes_moveis import analisar
from burngeoflow.analises.incrementos import calcular_incremento
from burngeoflow.analises.tr_igt import comparar_linhas, direcoes_reducao
from burngeoflow.processamento.medida import area

VERSAO = "indicadores-retro-2"
_LOCK = RLock()


def calcular(p1, p2, serie):
    patches = carregar_p1(p1)
    evento = patches[0].incendio
    grupos = defaultdict(list)
    originais = {}
    for p in patches:
        grupos[p.data].append(p)
        originais[p.data, p.rank] = p.geometria
    dias = sorted(grupos)
    linhas = {r["data"]: dict(r, id_incendio=evento) for r in serie}
    if list(linhas) != dias:
        raise ValueError("Calendário P1 divergente da série")
    ranks = {}
    geometrias = {}
    for f in json.loads(p2.read_text(encoding="utf8"))["features"]:
        props = f["properties"]
        d, r = props["data"], int(props["rank_global"])
        g = shape(f["geometry"])
        if d in ranks or int(props["id_incendio"]) != evento or not (g.equals_exact(originais[d, r], 0) or g.equals(originais[d, r])):
            raise ValueError("P2 não coincide com o componente P1 publicado")
        if int(linhas[d]["rank_p2"]) != r:
            raise ValueError("Rank P2 diverge da série")
        ranks[d], geometrias[d] = r, g
    ds = sorted(ranks)
    if not ds or ds != dias[-len(ds):] or ranks[ds[-1]] != 1:
        raise ValueError("Calendário P2 retrospectivo inválido")
    if ds != [d for d in dias if linhas[d]["p2_km2"] not in ("", None)]:
        raise ValueError("Datas P2 divergentes da série")

    projecao, reparados = projetar_patches(patches, permitir_partes_sem_area=True)
    crs = pyproj.CRS.from_proj4(projecao["definicao_laea_proj4"])
    inv = pyproj.Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    geod = pyproj.Geod(ellps="WGS84")
    indice = {(p.data, p.rank): p for p in patches}
    pontos, segmentos, indicadores, _, trajetorias, _ = analisar(
        {d: grupos[d] for d in ds}, geometrias, ranks, projecao,
        conferir_rastreamento=False,
    )
    transicoes, incrementos, reducoes, metricas_patch, vinculos = [], [], [], [], []
    ant = None
    tr_por_data = {r["data_atual"]: r for r in indicadores}
    for d in dias:
        grupo = sorted(grupos[d], key=lambda p: p.rank)
        row = linhas[d]
        total = float(row["total_km2"])
        areas = [p.area_m2 for p in grupo]
        formas = [indice_forma_vetorial(p.area_m2, p.perimetro_m) for p in grupo]
        for p, forma in zip(grupo, formas):
            metricas_patch.append(dict(id_incendio=evento, data=d, rank=p.rank,
                area_km2=p.area_gee_km2, area_laea_km2=p.area_m2/1e6,
                perimetro_laea_km=p.perimetro_m/1000, indice_forma=forma,
                reparo_projecao=p.reparado_apos_projecao, diferenca_reparo_m2=p.diferenca_reparo_m2))
        row.update(
            perimetro_p1_laea_km=sum(p.perimetro_m for p in grupo)/1000,
            indice_forma_medio_ponderado_area=sum(a*f for a,f in zip(areas,formas))/sum(areas),
            fragmentacao_divisao=1-sum((p.area_gee_km2/total)**2 for p in grupo),
            area_secundaria_km2=total-float(row["maior_km2"]),
            densidade_patches_por_km2=len(grupo)/total,
            p2_perimetro_laea_km=None, p2_indice_forma=None,
            jaccard_geometrico=None, delta_indice_forma=None,
            area_nova_evento_km2=None, area_perdida_evento_km2=None,
            taxa_nova_evento_km2_dia=None, eventos_convergencia=None,
            eventos_surgimento_sem_sobreposicao=None, eventos_divisao=None,
        )
        if d in ranks:
            p = indice[d,ranks[d]]
            row.update(p2_perimetro_laea_km=p.perimetro_m/1000,
                       p2_indice_forma=indice_forma_vetorial(p.area_m2,p.perimetro_m))
        atual = [originais[d,p.rank] for p in grupo]
        uniao = s.union_all(atual)
        if ant:
            d0, g0, u0 = ant
            dt = (date.fromisoformat(d)-date.fromisoformat(d0)).days
            nova = uniao.difference(u0)
            perdida = u0.difference(uniao)
            a, b = map(float, area([nova, perdida]))
            # Ancestralidade com interseção de área positiva; contato apenas não conta.
            pares = s.STRtree(g0).query(atual, predicate="intersects")
            filhos, pais = defaultdict(set), defaultdict(set)
            for i, j in zip(*pares):
                i,j = int(i),int(j)
                inter = float(area(atual[i].intersection(g0[j])))
                if inter > 0:
                    pais[i].add(j)
                    filhos[j].add(i)
                    vinculos.append(dict(id_incendio=evento,data_anterior=d0,data_atual=d,
                        rank_anterior=j+1,rank_atual=i+1,intersecao_km2=inter))
            t = dict(id_incendio=evento,data_anterior=d0,data_atual=d,dias_intervalo=dt,
                     area_nova_evento_km2=a,area_perdida_evento_km2=b,
                     taxa_nova_evento_km2_dia=a/dt,
                     eventos_convergencia=sum(len(v)>1 for v in pais.values()),
                     eventos_surgimento_sem_sobreposicao=len(atual)-len(pais),
                     eventos_divisao=sum(len(v)>1 for v in filhos.values()),
                     eventos_desaparecimento=len(g0)-len(filhos))
            row.update({k:v for k,v in t.items() if k in row and k!="id_incendio"})
            if d in tr_por_data:
                tr = tr_por_data[d]
                row.update(jaccard_geometrico=tr["jaccard_geometrico"], delta_indice_forma=tr["delta_indice_forma"])
                p0 = indice[d0,ranks[d0]].geometria
                p1m = indice[d,ranks[d]].geometria
                igt, componentes, _ = calcular_incremento(
                    p0,p1m,inv,geod,evento=evento,dia0=d0,dia1=d,descartar_sem_area=True)
                perdas, _, erro = direcoes_reducao(p0,p1m,inv,geod,
                    evento=evento,dia0=d0,dia1=d,descartar_sem_area=True)
                comp = comparar_linhas(tr,igt,n_reducao=len(perdas),
                                       soma_reducao_erro_m2=erro)
                incrementos.extend(componentes)
                reducoes.extend(perdas)
                t.update(comp)
                t.update(tr_deslocamento_centroide_km=tr["deslocamento_centroide_km"],
                         igt_azimute_ponderado_graus=igt["azimute_medio_ponderado_graus"],
                         p2_incremento_geometrico_km2=igt["area_nova_km2"],
                         p2_incremento_nova_area_evento_km2=float(row["nova_p2_km2"]),
                         p2_incremento_ja_queimado_km2=float(row["incorporada_km2"]),
                         p2_perda_wgs84_km2=float(row["perda_p2_km2"]),
                         nova_area_fora_p2_km2=float(area(nova.difference(geometrias[d]))))
            transicoes.append(t)
        ant = d, atual, uniao

    return dict(versao=VERSAO, id_incendio=evento, projecao=projecao,
                reparos_projecao=reparados,
                medida_areas="WGS84 integral; TR/IGT e forma em LAEA local; resíduos de dimensão 0/1 não compõem incrementos areais",
                validacao_externa=False,
                serie=list(linhas.values()), transicoes=transicoes,
                pontos=pontos, segmentos=segmentos, indicadores=indicadores,
                incrementos=incrementos, reducoes=reducoes,
                metricas_patch=metricas_patch, vinculos=vinculos,
                trajetorias={"type":"FeatureCollection","features":trajetorias})


def _csv(caminho, rows):
    campos = list(dict.fromkeys(k for r in rows for k in r))
    with caminho.open("w", encoding="utf8", newline="") as f:
        if campos:
            w = csv.DictWriter(f, fieldnames=campos)
            w.writeheader()
            w.writerows(rows)


def obter(pasta: Path, evento: int, meta: dict, serie: list):
    """Cache versionado, vinculado aos hashes dos produtos já verificados."""
    assinatura = {k: meta[k] for k in ("sha256_p1", "sha256_p2")}
    assinatura["sha256_serie"] = sha256((pasta/"serie.csv").read_bytes()).hexdigest()
    destino = pasta / VERSAO
    with _LOCK:
        arq = destino/"indicadores.json"
        if arq.is_file():
            doc = json.loads(arq.read_text(encoding="utf8"))
            if (doc.get("assinatura") == assinatura and doc.get("versao") == VERSAO
                    and doc.get("id_incendio") == evento):
                return doc
            raise ValueError("Indicadores incompatíveis com os produtos publicados")
        doc = calcular(pasta/f"P1_componentes_{evento}.geojson",
                       pasta/f"P2_regiao_movel_{evento}.geojson", serie)
        doc["assinatura"] = assinatura
        with TemporaryDirectory(dir=pasta) as tmp:
            base = Path(tmp)
            (base/"indicadores.json").write_text(json.dumps(doc,ensure_ascii=False,allow_nan=False),encoding="utf8")
            for nome in ("serie","transicoes","pontos","segmentos","indicadores","incrementos","reducoes","metricas_patch","vinculos"):
                _csv(base/f"{nome}.csv",doc[nome])
            (base/"trajetorias.geojson").write_text(json.dumps(doc["trajetorias"],allow_nan=False),encoding="utf8")
            base.rename(destino)
        return doc
