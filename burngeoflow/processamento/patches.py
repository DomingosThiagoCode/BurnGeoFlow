"""Exportação P1/P2 para o QGIS. Mantém topologia no espaço do GeoJSON."""

import csv
import json
import os
import re
import tempfile
import zipfile
from datetime import date
from pathlib import Path
from uuid import uuid4

import shapely as s
from .conectividade import grupos_conectados
from .medida import area
from burngeoflow.validacao.produtos import verificar
from .metodologia_v2 import _carregar, _hash, _retroceder

VERSAO = "patches-retro-1"


def regularizar_origem(g, dia, rank, reparos):
    """Reparo de anéis inválidos sem buffer, snapping ou proximidade.
    
    Integral de anéis inválidos é só referência numérica.
    Divergências são assinaladas para revisão; não são dados homologados.
    A decisão e o método ficam no manifesto.
    """
    if g.is_valid:
        return g
    reparado = s.make_valid(g)
    partes = [reparado]
    poligonos = []
    while partes:
        parte = partes.pop()
        if parte.geom_type == "Polygon" and not parte.is_empty:
            poligonos.append(parte)
        elif parte.geom_type in ("MultiPolygon", "GeometryCollection"):
            partes.extend(parte.geoms)
    if not poligonos:
        raise ValueError(f"{dia} rank {rank}: reparo sem área")
    novo = s.union_all(poligonos)
    antes, depois = map(float, area([g, novo]))
    delta = abs(depois-antes)*1e6
    info = dict(data=dia, rank=rank, motivo=s.is_valid_reason(g),
                metodo="make_valid_linework_partes_poligonais",
                area_original_integral_km2=antes, area_reparada_km2=depois,
                diferenca_m2=delta, tipo_original=g.geom_type,
                tipo_reparado=novo.geom_type,
                partes_originais=len(s.get_parts(g)),
                partes_reparadas=len(s.get_parts(novo)))
    if not novo.is_valid or novo.is_empty or not 0 < depois < float("inf"):
        raise ValueError(f"{dia} rank {rank}: reparo não poligonal: {info}")
    # Integral original inválida não é verdade de campo. Compare também
    # estrutura de anéis, sem usar a alternativa para escolher o P2.
    alternativo = s.make_valid(g, method="structure", keep_collapsed=False)
    divergencia = float(area(novo.symmetric_difference(alternativo)))*1e6
    info.update(divergencia_variantes_m2=divergencia,
                requer_revisao=delta > 1 or divergencia > 1)
    if info["requer_revisao"]:
        print(f"[AVISO] {dia} rank {rank}: reparo exige revisão científica ({delta:.3f} m²; variantes {divergencia:.3f} m²)", flush=True)
    reparos.append(info)
    return novo



def exportar(fonte: Path, raiz: Path, incendio: int):
    chave = os.getenv("BURNGEOFLOW_JOB_ID") or uuid4().hex
    if not re.fullmatch(r"[a-f0-9-]{32,36}", chave):
        raise ValueError("Identificador de tarefa inválido")
    destino = raiz / "patches" / chave
    destino.parent.mkdir(parents=True, exist_ok=True)
    assinatura = _hash(fonte)
    ident, dias, transforms = _carregar(fonte)
    if ident != incendio:
        raise ValueError("O ID do P1 difere do solicitado")
    grupos = {}
    reparos_origem = []
    k0 = total0 = 0.0
    for t, (dia, dados) in enumerate(dias.items(), 1):
        ranks, geoms = zip(*sorted(dados))
        geoms = tuple(regularizar_origem(g, dia, rank, reparos_origem)
                      for rank,g in zip(ranks,geoms))
        partes, origem = s.get_parts(geoms, return_index=True)
        componentes = []
        medidas = area(partes)
        for indices in grupos_conectados(partes):
            g = s.union_all(partes[indices]) if len(indices) > 1 else partes[indices[0]]
            if (
                not g.is_valid
                or g.is_empty
                or g.geom_type not in ("Polygon", "MultiPolygon")
            ):
                raise ValueError(f"{dia}: falha ao unir componentes")
            componentes.append(
                dict(
                    geometria=g,
                    ranks_origem=sorted({ranks[origem[i]] for i in indices}),
                    soma_km2=float(medidas[indices].sum()),
                )
            )
        areas = area([c["geometria"] for c in componentes])
        for c, a in zip(componentes, areas):
            if not 0 < a < float("inf"):
                raise ValueError(f"{dia}: área inválida")
            c["area_m2"] = float(a * 1e6)
        grupos[dia] = sorted(
            componentes, key=lambda c: (-c["area_m2"], c["ranks_origem"])
        )
        if t == 1 or t % 10 == 0 or t == len(dias):
            print(
                f"[P1] {t}/{len(dias)} {dia} | {len(componentes)} patches", flush=True
            )

    def centro(item):
        if "centro" not in item:
            item["centro"] = s.transform(
                item["geometria"], transforms["to_laea"].transform, interleaved=False
            ).centroid
        return item["centro"]

    print(f"[P1] Reparos auditados na origem: {len(reparos_origem)}", flush=True)
    print("[P2] Reconstruindo ancestrais do maior patch final", flush=True)
    trilha, empates = _retroceder(
        grupos, medir=lambda g: float(area(g) * 1e6), centro=centro, desempate_canonico=True
    )
    selecao = {x["data"]: x for x in trilha}
    with tempfile.TemporaryDirectory(dir=destino.parent) as temp:
        pasta = Path(temp)
        p1 = pasta / f"P1_componentes_{incendio}.geojson"
        p2 = pasta / f"P2_regiao_movel_{incendio}.geojson"
        serie = pasta / "serie.csv"
        with (
            p1.open("w", encoding="utf8") as a,
            p2.open("w", encoding="utf8") as b,
            serie.open("w", encoding="utf8", newline="") as arq,
        ):
            for f in (a, b):
                f.write('{"type":"FeatureCollection","features":[')
            writer = csv.writer(arq)
            writer.writerow(
                [
                    "data",
                    "patches",
                    "total_km2",
                    "maior_km2",
                    "rank_p2",
                    "p2_km2",
                    "dias",
                    "nova_p2_km2",
                    "incorporada_km2",
                    "perda_p2_km2",
                ]
            )
            anterior = None
            primeiro = True
            n = 0
            for dia, lista in grupos.items():
                total = sum(c["area_m2"] for c in lista) / 1e6
                escolhido = selecao.get(dia)
                regiao = [""] * 6
                for rank, c in enumerate(lista, 1):
                    g = c["geometria"]
                    km = c["area_m2"] / 1e6
                    props = dict(
                        metodologia=VERSAO,
                        area_atributo_fonte="WGS84_integral",
                        id_incendio=incendio,
                        data=dia,
                        rank=rank,
                        area_km2=km,
                        area_total_km2=total,
                        numero_componentes=len(lista),
                        eh_maior=int(rank == 1),
                        proporcao_area_pct=100 * km / total,
                        ranks_origem=",".join(map(str, c["ranks_origem"])),
                        residuo_uniao_m2=(c["soma_km2"] - km) * 1e6,
                    )
                    prefix = (
                        '{"type":"Feature","geometry":'
                        + s.to_geojson(g)
                        + ',"properties":'
                    )
                    a.write(
                        ("" if primeiro else ",")
                        + prefix
                        + json.dumps(props, allow_nan=False)
                        + "}"
                    )
                    primeiro = False
                    if escolhido and rank == escolhido["rank"]:
                        n += 1
                        props.update(
                            delta_area_km2=0.0,
                            delta_area_total_km2=0.0,
                            ordem_temporal=n,
                            rank_global=rank,
                            metodo_continuidade=escolhido["metodo"],
                            representatividade_pct=100 * km / total,
                        )
                        regiao = [rank, km, None, None, None, None]
                        if anterior:
                            d0, g0 = anterior
                            outros = [
                                x["geometria"]
                                for x in grupos[d0]
                                if x["geometria"] is not g0
                                and x["geometria"].intersects(g)
                            ]
                            acrescimo = g.difference(g0)
                            u = s.union_all(outros)
                            nova, inc, perda = area(
                                [
                                    acrescimo.difference(u),
                                    acrescimo.intersection(u),
                                    g0.difference(g),
                                ]
                            )
                            delta = (
                                date.fromisoformat(dia) - date.fromisoformat(d0)
                            ).days
                            erro = abs(km - area(g0) - nova - inc + perda) * 1e6
                            if erro > 1:
                                raise ValueError(
                                    f"{dia}: balanço D-005 divergente em {erro} m²"
                                )
                            props.update(
                                delta_area_km2=km - k0,
                                delta_area_total_km2=total - total0,
                                dias=delta,
                                nova_p2_km2=nova,
                                incorporada_km2=inc,
                                perda_p2_km2=perda,
                                residuo_m2=erro,
                            )
                            regiao[2:] = [delta, nova, inc, perda]
                        b.write(
                            ("" if n == 1 else ",")
                            + prefix
                            + json.dumps(props, allow_nan=False)
                            + "}"
                        )
                        anterior = (dia, g)
                        k0, total0 = km, total
                writer.writerow(
                    [dia, len(lista), total, lista[0]["area_m2"] / 1e6, *regiao]
                )
            for f in (a, b):
                f.write("]}")
        if _hash(fonte) != assinatura:
            raise ValueError("P1 alterado durante a execução")
        verificacao = verificar(p1, p2, metodologia_v2=True)
        meta = dict(
            verificacao=verificacao,
            id_incendio=incendio,
            versao=VERSAO,
            sha256_fonte=assinatura,
            sha256_p1=_hash(p1),
            sha256_p2=_hash(p2),
            sha256_serie=_hash(serie),
            datas_p1=len(dias),
            datas_p2=n,
            inicio_p2=min(selecao),
            fim_p2=max(selecao),
            transicoes_p1=max(0, len(dias) - 1),
            transicoes_p2=max(0, n - 1),
            analise_temporal_aplicavel_p2=n > 1,
            observacao_temporal=("Sem transição P2 observada: incrementos e direções não aplicáveis."
                                 if n == 1 else "Incrementos calculados apenas entre observações do P2."),

            empates=empates,
            versao_desempate="sha256_wkb_normalizado_v1",
            linhagem_ambigua=any(e["criterio"]=="sha256_wkb_normalizado_v1" for e in empates),
            reparos_origem=reparos_origem,
            limiar_revisao_reparo_area_m2=1,
            area="WGS84, integral nas arestas lineares lon/lat",
            validacao_externa=False,
        )
        manifesto = pasta / "manifesto.json"
        manifesto.write_text(
            json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf8"
        )
        print("[ANÁLISE] Calculando paisagem, linhagens, forma e TR/IGT do P2 retrospectivo", flush=True)
        from burngeoflow.analises.indicadores_patches import obter, VERSAO as VERSAO_INDICADORES
        erro_analise = None
        try:
            with serie.open(encoding="utf8", newline="") as f:
                obter(pasta, incendio, meta, list(csv.DictReader(f)),
                      retomada=destino.parent/".retomada")
        except Exception as exc:
            erro_analise = exc
        zipnome = f"BurnGeoFlow_{incendio}.zip"
        with zipfile.ZipFile(
            pasta / zipnome, "w", zipfile.ZIP_DEFLATED, compresslevel=1
        ) as z:
            for item in (p1, p2, serie, manifesto):
                z.write(item, item.name)
            for item in (pasta / VERSAO_INDICADORES).glob("*"):
                z.write(item, str(item.relative_to(pasta)))
        with zipfile.ZipFile(pasta / zipnome) as z:
            if z.testzip():
                raise ValueError("ZIP inválido")
        pasta.rename(destino)
    if n == 1:
        print("[PATCHES] Uma posição P2: exportação espacial válida, sem transições temporais.", flush=True)
    print(f"[PATCHES] {destino / zipnome}", flush=True)
    if erro_analise:
        raise RuntimeError(f"Geometrias publicadas; falha no cálculo de indicadores: {erro_analise}") from erro_analise
    print("[ANÁLISE] Indicadores disponíveis no Atlas", flush=True)
    return destino / zipnome
