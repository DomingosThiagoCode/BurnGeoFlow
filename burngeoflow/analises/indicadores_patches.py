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
from io import StringIO
from pathlib import Path
import platform
from tempfile import TemporaryDirectory
from threading import RLock

import pyproj
import shapely as s
from shapely.geometry import shape

from burngeoflow.analises.paisagem import carregar_p1, indice_forma_vetorial, projetar_patches
from burngeoflow.analises.regioes_moveis import analisar
from burngeoflow.analises.incrementos import calcular_incremento
from burngeoflow.analises.tr_igt import (azimute_centroide_incremento, comparar_linhas,
                                            direcoes_reducao)
from burngeoflow.processamento.medida import area
from burngeoflow.processamento.leitura import feicoes
from burngeoflow.analises.retomada import Retomada

VERSAO = "indicadores-retro-3"
_LOCK = RLock()



def razoes_tr(linha, segmentos):
    """Razões da dissertação (2024, pp. 39–41, Eq. 3.2–3.3).

    Usa diferenças de coordenadas dos descritores TR projetados em LAEA,
    não as amplitudes da caixa envolvente do polígono integral. Norte e
    leste são positivos; sul e oeste mantêm o sinal da coordenada, não
    o sinal de avanço para fora. Denominador zero resulta em None, sem
    inventar limiar de proximidade; valores próximos de zero são expostos.
    Razões entre datas seguem a convenção explícita atual/anterior.
    """
    direcoes = {r["ponto"]: r for r in segmentos}
    n = direcoes["norte"]["delta_y_laea_km"]
    sul = direcoes["sul"]["delta_y_laea_km"]
    e = direcoes["leste"]["delta_x_laea_km"]
    w = direcoes["oeste"]["delta_x_laea_km"]
    ns, lo = abs(n-sul), abs(e-w)

    def dividir(num, den):
        return num/den if den != 0 else None

    escala = dividir(linha["area_atual_km2"], linha["area_anterior_km2"])
    return dict(
        tr_extent_ns_km=ns, tr_extent_lo_km=lo,
        tr_relativo_norte=dividir(n, ns), tr_relativo_sul=dividir(sul, ns),
        tr_relativo_leste=dividir(e, lo), tr_relativo_oeste=dividir(w, lo),
        tr_assimetria_ns_lo=dividir(ns, lo),
        tr_razao_area_atual_anterior=escala,
        tr_variacao_area_pct=(100*(escala-1) if escala is not None else None),
        tr_razao_forma_atual_anterior=dividir(linha["indice_forma_atual"],
                                             linha["indice_forma_anterior"]),
    )


def calcular(p1, p2, serie, estado=None):
    if estado:
        estado.registrar("leitura_p1")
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
    if estado:
        estado.registrar("leitura_p2", patches=len(patches))
    for f in feicoes(p2):
        props = f["properties"]
        d, r = props["data"], int(props["rank_global"])
        g = shape(f["geometry"])
        if d in ranks or int(props["id_incendio"]) != evento or not (g.equals_exact(originais[d, r], 0) or g.equals(originais[d, r])):
            raise ValueError("P2 não coincide com o componente P1 publicado")
        if int(linhas[d]["rank_p2"]) != r:
            raise ValueError("Rank P2 diverge da série")
        # Evita uma segunda cópia GEOS apenas se as sequências de vértices coincidem.
        ranks[d], geometrias[d] = r, originais[d,r] if g.equals_exact(originais[d,r],0) else g
    ds = sorted(ranks)
    if not ds or ds != dias[-len(ds):] or ranks[ds[-1]] != 1:
        raise ValueError("Calendário P2 retrospectivo inválido")
    if ds != [d for d in dias if linhas[d]["p2_km2"] not in ("", None)]:
        raise ValueError("Datas P2 divergentes da série")

    if estado:
        if estado.verificar_fontes:
            estado.verificar_fontes()
        estado.registrar("projecao_laea", datas=len(dias))
    projecao, reparados = projetar_patches(patches, permitir_partes_sem_area=True)
    crs = pyproj.CRS.from_proj4(projecao["definicao_laea_proj4"])
    inv = pyproj.Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    geod = pyproj.Geod(ellps="WGS84")
    indice = {(p.data, p.rank): p for p in patches}
    if estado:
        estado.registrar("trajetorias", posicoes=len(ds))
    salvo = estado.obter("trajetorias") if estado else None
    if salvo is None:
        pontos, segmentos, indicadores, _, trajetorias, _ = analisar(
            {d: grupos[d] for d in ds}, geometrias, ranks, projecao,
            conferir_rastreamento=False,
        )
        if estado:
            estado.salvar("trajetorias", [pontos, segmentos, indicadores, trajetorias])
    else:
        pontos, segmentos, indicadores, trajetorias = salvo
    seg_por_data = defaultdict(list)
    for seg in segmentos:
        seg_por_data[seg["data_atual"]].append(seg)
    for tr in indicadores:
        tr.update(razoes_tr(tr, seg_por_data[tr["data_atual"]]))
    transicoes, incrementos, reducoes, metricas_patch, vinculos = [], [], [], [], []
    ant = None
    tr_por_data = {r["data_atual"]: r for r in indicadores}
    for numero,d in enumerate(dias):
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
            representatividade_p2_pct=None,
            dominancia_maior_pct=100*float(row["maior_km2"])/total,
            jaccard_geometrico=None, delta_indice_forma=None,
            area_nova_evento_km2=None, area_perdida_evento_km2=None,
            taxa_nova_evento_km2_dia=None, eventos_convergencia=None,
            eventos_surgimento_sem_sobreposicao=None, eventos_divisao=None,
        )
        if d in ranks:
            p = indice[d,ranks[d]]
            row.update(p2_perimetro_laea_km=p.perimetro_m/1000,
                       p2_indice_forma=indice_forma_vetorial(p.area_m2,p.perimetro_m),
                       representatividade_p2_pct=100*float(row["p2_km2"])/total)
        atual = [originais[d,p.rank] for p in grupo]
        if ant:
            d0, g0, u0 = ant
            if estado:
                estado.registrar("intervalo", anterior=d0, data=d, indice=numero, total=len(dias)-1)
            salvo = estado.obter(d) if estado else None
            if salvo is not None:
                t, atualizacoes, links, ganhos, perdas = salvo
                transicoes.append(t)
                row.update(atualizacoes)
                vinculos.extend(links)
                incrementos.extend(ganhos)
                reducoes.extend(perdas)
                ant = d, atual, None
                continue
            if u0 is None:
                u0 = s.union_all(g0)
            uniao = s.union_all(atual)
            inicio_v, inicio_i, inicio_r = len(vinculos), len(incrementos), len(reducoes)
            dt = (date.fromisoformat(d)-date.fromisoformat(d0)).days
            nova = uniao.difference(u0)
            perdida = u0.difference(uniao)
            a, b = map(float, area([nova, perdida]))
            # Ancestralidade com interseção de área positiva; contato apenas não conta.
            pares = s.STRtree(g0).query(atual, predicate="intersects")
            filhos, pais = defaultdict(set), defaultdict(set)
            for i, j in zip(*pares):
                i,j = int(i),int(j)
                try:
                    inter = float(area(atual[i].intersection(g0[j])))
                except Exception as exc:
                    raise ValueError(f"Interseção {d0} rank {j+1} -> {d} rank {i+1}: {exc}") from exc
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
                igt, componentes, ganho = calcular_incremento(
                    p0,p1m,inv,geod,evento=evento,dia0=d0,dia1=d,descartar_sem_area=True)
                perdas, _, erro = direcoes_reducao(p0,p1m,inv,geod,
                    evento=evento,dia0=d0,dia1=d,descartar_sem_area=True)
                comp = comparar_linhas(tr,igt,n_reducao=len(perdas),
                                       soma_reducao_erro_m2=erro,
                                       az_nova_total=azimute_centroide_incremento(p0, ganho, inv, geod))
                comp.update(igt_erro_fechamento_area_m2=igt["erro_fechamento_area_m2"],
                            igt_erro_soma_componentes_m2=igt["erro_soma_componentes_m2"])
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
            if estado:
                estado.salvar(d,[t,row,vinculos[inicio_v:],incrementos[inicio_i:],reducoes[inicio_r:]])
        else:
            uniao = None
        ant = d, atual, uniao

    return dict(versao=VERSAO, id_incendio=evento, projecao=projecao,
                reparos_projecao=reparados,
                ambiente=dict(python=platform.python_version(), shapely=s.__version__,
                              geos=s.geos_version_string, pyproj=pyproj.__version__,
                              proj=pyproj.proj_version_str),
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


def obter(pasta: Path, evento: int, meta: dict, serie: list, *, retomada=None):
    """Cache versionado, vinculado aos hashes dos produtos já verificados."""
    assinatura = {k: meta[k] for k in ("sha256_p1", "sha256_p2")}
    serie_bytes = (pasta/"serie.csv").read_bytes()
    assinatura["sha256_serie"] = sha256(serie_bytes).hexdigest()
    if meta.get("sha256_serie") and meta["sha256_serie"] != assinatura["sha256_serie"]:
        raise ValueError("SHA-256 da série diverge do manifesto")
    destino = pasta / VERSAO
    p1 = pasta/f"P1_componentes_{evento}.geojson"
    p2 = pasta/f"P2_regiao_movel_{evento}.geojson"

    def conferir_fontes():
        for chave, caminho in (("sha256_p1",p1),("sha256_p2",p2),
                               ("sha256_serie",pasta/"serie.csv")):
            with caminho.open("rb") as arq:
                h = sha256()
                for bloco in iter(lambda: arq.read(1024**2), b""):
                    h.update(bloco)
            if h.hexdigest() != assinatura[chave]:
                raise ValueError(f"Fonte alterada durante geração de indicadores: {chave}")
    with _LOCK:
        conferir_fontes()
        arq = destino/"indicadores.json"
        if arq.is_file():
            doc = json.loads(arq.read_text(encoding="utf8"))
            if (doc.get("assinatura") == assinatura and doc.get("versao") == VERSAO
                    and doc.get("id_incendio") == evento):
                return doc
            raise ValueError("Indicadores incompatíveis com os produtos publicados")
        # A série usada corresponde aos mesmos bytes assinados, não a uma
        # lista que outro chamador possa ter modificado após ler o arquivo.
        canonica = list(csv.DictReader(StringIO(serie_bytes.decode("utf8"), newline="")))
        estado = Retomada(retomada or pasta/".retomada",assinatura,evento,VERSAO,conferir_fontes)
        try:
            doc = calcular(p1, p2, canonica, estado)
            estado.registrar("publicacao")
            doc["assinatura"] = assinatura
            with TemporaryDirectory(dir=pasta) as tmp:
                base = Path(tmp)
                (base/"indicadores.json").write_text(json.dumps(doc,ensure_ascii=False,allow_nan=False),encoding="utf8")
                for nome in ("serie","transicoes","pontos","segmentos","indicadores","incrementos","reducoes","metricas_patch","vinculos"):
                    _csv(base/f"{nome}.csv",doc[nome])
                (base/"trajetorias.geojson").write_text(json.dumps(doc["trajetorias"],allow_nan=False),encoding="utf8")
                conferir_fontes()
                base.rename(destino)
            estado.registrar("concluido")
        except Exception as exc:
            estado.falha(exc)
            raise
        return doc
