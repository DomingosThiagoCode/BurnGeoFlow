"""Combina calendários P1/P2 e balanços D-005 de uma preparação v2 experimental."""
from __future__ import annotations

import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import sys

from shapely.geometry import shape

from burngeoflow.validacao.produtos import (
    VERSOES_EXPERIMENTAIS,
    campos_produtos,
    conferir_colecao,
    exigir,
    inteiro,
    numero,
    proximo,
    verificar_feicoes,
)

CAMPOS_BALANCO = (
    "expansao_bruta_m2",
    "area_nova_observada_m2",
    "area_previamente_queimada_incorporada_m2",
    "area_perdida_m2",
    "variacao_liquida_m2",
    "p2_anterior_fora_p1_m2",
    "erro_particao_expansao_m2",
)


def _ler_artefato(pasta: Path, nome: str, manifesto: dict, campo_sha: str) -> dict:
    conteudo = (pasta / nome).read_bytes()
    exigir(sha256(conteudo).hexdigest() == manifesto.get(campo_sha),
           f"SHA-256 não confere para {nome}")
    dados = json.loads(conteudo)
    exigir(isinstance(dados, dict), f"Objeto JSON esperado em {nome}")
    return dados


def _ordenar_balancos(dados: dict, evento: int, versao: str, p2_por_dia: dict) -> list[dict]:
    exigir(inteiro(dados.get("id_incendio"), "id_incendio") == evento
           and dados.get("metodologia") == versao
           and dados.get("referencia_temporal") == "datas_observadas_da_regiao_p2",
           "Identificação ou referência temporal do balanço incompatível")
    transicoes = dados.get("transicoes")
    exigir(isinstance(transicoes, list), "Balanço sem lista de transições")
    por_par = {}
    for balanco in transicoes:
        exigir(isinstance(balanco, dict), "Transição inválida no balanço")
        de, ate = balanco.get("data_anterior"), balanco.get("data_atual")
        exigir(isinstance(de, str) and isinstance(ate, str), "Datas inválidas no balanço")
        exigir((de, ate) not in por_par, f"Transição repetida no balanço: {de}/{ate}")
        por_par[de, ate] = balanco

    dias = sorted(p2_por_dia)
    pares = list(zip(dias, dias[1:]))
    exigir(set(por_par) == set(pares), "Balanço não corresponde ao calendário de P2")
    resultado = []
    for de, ate in pares:
        balanco = por_par[de, ate]
        intervalo = (date.fromisoformat(ate) - date.fromisoformat(de)).days
        exigir(inteiro(balanco.get("id_incendio"), "id_incendio") == evento
               and inteiro(balanco.get("dias_intervalo"), "dias_intervalo") == intervalo
               and balanco.get("lacuna_temporal") is (intervalo > 1),
               f"Evento ou intervalo inconsistente no balanço: {de}/{ate}")
        areas = {campo: numero(balanco.get(campo), campo) for campo in CAMPOS_BALANCO}
        exigir(all(area >= 0 for campo, area in areas.items() if campo != "variacao_liquida_m2"),
               f"Área negativa no balanço: {de}/{ate}")
        bruta = areas["expansao_bruta_m2"]
        nova = areas["area_nova_observada_m2"]
        incorporada = areas["area_previamente_queimada_incorporada_m2"]
        perda = areas["area_perdida_m2"]
        exigir(proximo(bruta, nova + incorporada)
               and proximo(areas["variacao_liquida_m2"], bruta - perda)
               and proximo(areas["erro_particao_expansao_m2"], abs(bruta - nova - incorporada)),
               f"Balanço de áreas não fecha: {de}/{ate}")
        exigir(proximo(areas["variacao_liquida_m2"] / 1_000_000,
                       p2_por_dia[ate]["delta_area_km2"]),
               f"Variação líquida incompatível com atributos de P2: {de}/{ate}")
        resultado.append({
            "data_anterior": de,
            "data_atual": ate,
            "dias_intervalo": intervalo,
            "lacuna_temporal": intervalo > 1,
            **areas,
        })
    return resultado


def _conferir_grafo(grafo: dict, evento: int, versao: str, ranks: dict, percurso: dict) -> None:
    exigir(grafo.get("id_incendio") == evento and grafo.get("metodologia") == versao
           and grafo.get("criterio_ancestralidade") == "intersecao_laea_com_area_positiva",
           "Identificação do grafo P1 incompatível")
    dias = sorted(ranks)
    transicoes = grafo.get("transicoes")
    pares = list(zip(dias, dias[1:]))
    exigir(isinstance(transicoes, list) and len(transicoes) == len(pares),
           "Calendário do grafo P1 incompatível")
    for (de, ate), transicao in zip(pares, transicoes):
        exigir(isinstance(transicao, dict)
               and (transicao.get("data_anterior"), transicao.get("data_atual")) == (de, ate)
               and isinstance(transicao.get("arestas"), list)
               and isinstance(transicao.get("contatos_sem_area"), list),
               f"Transição do grafo P1 inválida: {de}/{ate}")
        arestas = set()
        for grupo in ("arestas", "contatos_sem_area"):
            vistos = set()
            for item in transicao[grupo]:
                exigir(isinstance(item, dict), f"Vínculo do grafo P1 inválido: {de}/{ate}")
                par = (inteiro(item.get("rank_anterior"), "rank_anterior"),
                       inteiro(item.get("rank_atual"), "rank_atual"))
                exigir(par[0] in ranks[de] and par[1] in ranks[ate]
                       and par not in vistos and par not in arestas,
                       f"Ranks inválidos ou repetidos no grafo P1: {de}/{ate}")
                vistos.add(par)
                if grupo == "arestas":
                    exigir(numero(item.get("intersecao_m2"), "intersecao_m2") > 0,
                           f"Aresta sem área positiva no grafo P1: {de}/{ate}")
                else:
                    exigir(inteiro(item.get("dimensao"), "dimensao") in (0, 1),
                           f"Dimensão inválida no grafo P1: {de}/{ate}")
            if grupo == "arestas":
                arestas = vistos
        if de in percurso and ate in percurso:
            exigir((percurso[de], percurso[ate]) in arestas,
                   f"Percurso P2 ausente do grafo P1: {de}/{ate}")


def integrar(pasta: Path) -> dict:
    """Lê a pasta versionada e retorna a série experimental, sem gravar nela."""
    manifesto = json.loads((pasta / "manifesto_metodologia.json").read_bytes())
    estado = json.loads((pasta / "estado_preprocessamento.json").read_bytes())
    exigir(isinstance(manifesto, dict)
           and manifesto.get("metodologia") in VERSOES_EXPERIMENTAIS
           and manifesto.get("estado") == "preprocessado_nao_integrado",
           "Manifesto de pré-processamento v2 incompatível")
    evento = inteiro(manifesto.get("id_incendio"), "id_incendio")
    versao = manifesto["metodologia"]
    exigir(isinstance(estado, dict)
           and estado.get("id_incendio") == evento
           and estado.get("versao") == versao
           and estado.get("estado") == "preprocessado_nao_integrado",
           "Pré-processamento v2 sem conclusão registrada")

    nome_p1 = f"P1_componentes_{evento}.geojson"
    nome_p2 = f"P2_regiao_movel_{evento}.geojson"
    campos_p1, campos_p2 = campos_produtos(metodologia_v2=True)
    p1 = conferir_colecao(
        _ler_artefato(pasta, nome_p1, manifesto, "sha256_p1_v2"), pasta / nome_p1, campos_p1,
    )
    p2 = conferir_colecao(
        _ler_artefato(pasta, nome_p2, manifesto, "sha256_p2_v2"), pasta / nome_p2, campos_p2,
    )
    validacao = verificar_feicoes(p1, p2, metodologia_v2=True)
    exigir(validacao["id_incendio"] == evento and validacao["metodologia"] == versao,
           "Evento ou metodologia dos GeoJSONs diverge do manifesto")
    geometrias_p1 = {}
    ranks_por_dia = {}
    for feicao in p1:
        prop = feicao["properties"]
        dia, rank = prop["data"], prop["rank"]
        geom = shape(feicao["geometry"])
        exigir(not geom.is_empty and geom.is_valid, f"P1 inválido: {dia} rank {rank}")
        geometrias_p1[dia, rank] = geom
        ranks_por_dia.setdefault(dia, set()).add(rank)
    percurso = {}
    for feicao in p2:
        prop = feicao["properties"]
        dia, rank = prop["data"], prop["rank_global"]
        geom = shape(feicao["geometry"])
        exigir(not geom.is_empty and geom.is_valid and geom.equals(geometrias_p1[dia, rank]),
               f"Geometria P2 diverge do componente de P1: {dia} rank {rank}")
        percurso[dia] = rank

    nome_grafo = "grafo_temporal_p1.json"
    if versao.endswith("_grafo-v1"):
        grafo = _ler_artefato(pasta, nome_grafo, manifesto, "sha256_grafo_temporal_p1")
        _conferir_grafo(grafo, evento, versao, ranks_por_dia, percurso)

    nome_balanco = "balanco_expansao_p2.json"
    dados_balanco = _ler_artefato(pasta, nome_balanco, manifesto, "sha256_balanco_expansao_p2")
    p1_maior_por_dia = {
        item["properties"]["data"]: item["properties"]
        for item in p1 if item["properties"]["rank"] == 1
    }
    p2_por_dia = {item["properties"]["data"]: item["properties"] for item in p2}
    diarias = []
    for dia, patch in sorted(p1_maior_por_dia.items()):
        regiao = p2_por_dia.get(dia)
        diarias.append({
            "data": dia,
            "area_total_p1_km2": patch["area_total_km2"],
            "numero_componentes_p1": patch["numero_componentes"],
            "rank_p2": regiao["rank_global"] if regiao else None,
            "area_p2_km2": regiao["area_km2"] if regiao else None,
            "representatividade_p2_pct": regiao["representatividade_pct"] if regiao else None,
        })
    balancos = _ordenar_balancos(dados_balanco, evento, versao, p2_por_dia)
    exigir(manifesto.get("datas_p1") == len(diarias)
           and manifesto.get("datas_p2") == len(p2_por_dia)
           and manifesto.get("primeira_data_p2") == min(p2_por_dia)
           and manifesto.get("ultima_data_p2") == max(p2_por_dia)
           and manifesto.get("transicoes_balanco_d005") == len(balancos),
           "Calendários ou quantidade de transições divergem do manifesto")
    return {
        "id_incendio": evento,
        "metodologia": versao,
        "versao_esquema": 1,
        "estado": "serie_experimental",
        "sha256_insumos": {
            nome_p1: manifesto["sha256_p1_v2"],
            nome_p2: manifesto["sha256_p2_v2"],
            nome_balanco: manifesto["sha256_balanco_expansao_p2"],
            **({nome_grafo: manifesto["sha256_grafo_temporal_p1"]}
               if versao.endswith("_grafo-v1") else {}),
        },
        "datas_p1": len(diarias),
        "datas_p2": len(p2_por_dia),
        "observacoes": diarias,
        "transicoes_p2": balancos,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pasta", type=Path, help="Pasta versionada com manifesto_metodologia.json")
    args = parser.parse_args()
    try:
        print(json.dumps(integrar(args.pasta), ensure_ascii=False, indent=2, allow_nan=False))
    except (OSError, ValueError) as exc:
        print(f"FALHA: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
