"""Confere os relatórios transportáveis do piloto, sem rede e sem abrir os ZIPs.

A conferência dos perímetros e do cache continua a cargo da máquina de origem.
O SHA-256 detecta inconsistências de conteúdo, sem autenticar o remetente.
"""
from argparse import ArgumentParser
from collections import Counter
from datetime import date
from hashlib import sha256
import json
import math
from pathlib import Path
import re

from scripts.homologar_piloto import (
    DESENHO, DIGEST, RAIZ, REGIOES, assinatura, carregar,
)


def digest(valor):
    return sha256(json.dumps(valor, sort_keys=True, allow_nan=False).encode()).hexdigest()


def ler(arquivo):
    def campos_unicos(pares):
        d = dict(pares)
        if len(d) != len(pares):
            raise ValueError("Chave JSON duplicada")
        return d

    doc = json.loads(arquivo.read_bytes(), object_pairs_hook=campos_unicos)
    recebido = doc.pop("sha256_relatorio", None)
    if digest(doc) != recebido:
        raise ValueError("SHA-256 do relatório divergente")
    return doc


def verificar_codigo(codigo):
    # Os caminhos vêm do checkout local, nunca de um relatório recebido.
    local = assinatura()
    if codigo.keys() != local.keys():
        raise ValueError("Conjunto de arquivos do piloto divergente")
    for nome, esperado in local.items():
        if codigo[nome] == esperado:
            continue
        raiz = RAIZ / "burngeoflow" if nome.startswith(("analises/", "processamento/")) else RAIZ
        lf = (raiz / nome).read_bytes().replace(b"\r\n", b"\n")
        if codigo[nome] not in (sha256(lf).hexdigest(), sha256(lf.replace(b"\n", b"\r\n")).hexdigest()):
            raise ValueError(f"Código diferente em {nome}")


def catalogo(regioes):
    if set(regioes) != set(REGIOES):
        raise ValueError("Faltam recortes no catálogo")
    for nome, area in regioes.items():
        if (area["origem"] not in ("GEE", "cache local") or area["cache_identico"] is not True
                or not area["inicio"] == area["fim"] == "2020-09-01"
                or not 0 <= area["ids_distintos"] == area["eventos_ano"] <= area["registros"]
                or area["recortes"] < 1
                or not all(re.fullmatch("[0-9a-f]{64}", area[k]) for k in ("hash_aoi", "eventos_sha256"))
                or (area["eventos_ano"] == 0 and (area["registros"] or area["eventos_sha256"] != digest([])))):
            raise ValueError(f"Catálogo incoerente em {nome}")
    if regioes["desenho"]["hash_aoi"] != digest(DESENHO["geometria"]):
        raise ValueError("Polígono de teste divergente")
    return all(r["origem"] == "GEE" for r in regioes.values())


def conferir_evento(item, candidato):
    eid = candidato["id"]
    a, b, c = item["avaliacao"], item["segmentacao"], item["conferencia"]
    n, m = item["datas_p1"], item["datas_p2"]
    inicio, fim = map(date.fromisoformat, (item["inicio_p1"], item["fim_p1"]))
    if (not eid == item["id"] == a["id"] == b["id_incendio"] == c["id_incendio"]
            or item["metodologia"] != "patches-retro-1" or item["versao"] != "indicadores-retro-3"
            or item["status"] != "conferido" or item["falhas"] != 0
            or item["falhas_por_campo"] or item["verificacoes"] <= 0
            or item["aquisicao"]["colecao"] != f"JRC/GWIS/GlobFire/v2/DailyPerimeters/{candidato['ano']}"
            or c["equivalente_apos_normalizar_fim_de_linha"] is not True
            or c["sha256_p1_original"] != item["sha256"]["fonte"]
            or b["sha256_serie"] != item["sha256"]["serie"] or b["validacao_externa"] is not False):
        raise ValueError(f"Identidade, origem ou verificação inválida em {eid}")
    if (not 1 <= m <= n <= (fim-inicio).days + 1 or n != c["datas"] or n != a["datas"]
            or n - candidato["datas_aoi"] != item["diferenca_datas_aoi"]
            or a["pares_p1"] != n - 1 or a["pares_p2"] != m - 1 or a["sem_par_p2"] != n - m
            or not 0 <= a["sem_ganho"] <= m - 1
            or not 0 <= a["tr_igt"]["n"] <= m - 1 - a["sem_ganho"]
            or a["convergencia_p1"]["n"] + a["sem_convergencia_p1"]["n"] != a["tr_igt"]["n"]):
        raise ValueError(f"Calendário ou cobertura incompatível em {eid}")
    cenarios = b["cenarios"]
    if len(cenarios) != 12 or {(r["cenario"], r["rho_diario"]) for r in cenarios} != {
        (nome, rho) for nome in "ABCD" for rho in (0, 0.5, 0.9)
    }:
        raise ValueError(f"Grade de sensibilidade incompleta em {eid}")
    pico = a["concentracao"]["maximo"]
    if pico is not None and not 0 <= pico <= math.nextafter(1.0, math.inf):
        raise ValueError(f"Concentração fora do intervalo em {eid}")
    return dict(
        id=eid, estrato=candidato["estrato"], datas_p1=n, datas_p2=m,
        verificacoes=item["verificacoes"], pares_p2=a["pares_p2"],
        pares_direcionais=a["tr_igt"]["n"], sem_ganho=a["sem_ganho"],
        componentes=item["registros_componentes"], paginas=c["paginas"],
        convergencias=item["grafo"].get("eventos_convergencia", 0),
        alerta_arredondamento=pico is not None and pico > 1,
        discordancia_maxima_graus=a["tr_igt"]["maximo"], bic=b["estado"],
        segundos=item["segundos"], pico_rss_amostrado_bytes=item["pico_rss_amostrado_bytes"],
    )


def consolidar(arquivos):
    plano = carregar()
    if not 1 <= len(arquivos) <= 3:
        raise ValueError("Forneça de uma a três rodadas em ordem")
    linhas, fontes, pendentes = [], [], []
    for numero, arquivo in enumerate(arquivos, 1):
        d = ler(arquivo)
        tarefas = [r for r in plano if r["rodada"] == numero]
        if (d["rodada"] != numero or d["plano_sha256"] != DIGEST
                or d["candidatos"] != tarefas or d["validacao_externa"] is not False):
            raise ValueError("Ordem das rodadas ou plano incompatível")
        verificar_codigo(d["codigo"])
        if numero == 1:
            codigo = d["codigo"]
            remoto = catalogo(d["catalogo"]) if d["concluida"] or len(d["catalogo"]) == 3 else False
        elif d["codigo"] != codigo or d["catalogo"]:
            raise ValueError("Outra versão de código ou repetição do catálogo")
        fontes.append(digest(d))
        itens = d["resultados"]
        if (len(itens) > len(tarefas) or
                (d["concluida"] and (len(itens) != len(tarefas) or "interrupcao" in d)) or
                (not d["concluida"] and numero < len(arquivos))):
            raise ValueError("Rodada incompleta ou resultados em excesso")
        inicio = len(linhas)
        for j, r in enumerate(tarefas):
            if j >= len(itens):
                pendentes.append(r["id"])
            else:
                linhas.append(conferir_evento(itens[j], r))
        atuais = linhas[inicio:]
        if d["cobertura"] != dict(
            selecionados=len(tarefas), conferidos=len(atuais),
            pares_p2=sum(i["pares_p2"] for i in atuais),
            pares_direcionais=sum(i["pares_direcionais"] for i in atuais),
        ):
            raise ValueError(f"Cobertura divergente na rodada {numero}")
    totais = {k: sum(i[k] for i in linhas) for k in (
        "datas_p1", "datas_p2", "verificacoes", "pares_p2", "pares_direcionais",
        "sem_ganho", "componentes", "paginas", "convergencias", "segundos",
    )}
    return dict(
        plano_sha256=DIGEST, relatorios_sha256=fontes, catalogo_gee_registrado=remoto,
        planejados=len(plano), conferidos=len(linhas), pendentes_na_rodada=pendentes,
        sem_relatorio=[i["id"] for i in plano if i["rodada"] > len(arquivos)],
        ultima_rodada_concluida=d["concluida"], totais=totais,
        segmentacao=dict(Counter(i["bic"] for i in linhas)), eventos=linhas,
        validacao_externa=False,
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("relatorios", type=Path, nargs="+")
    args = parser.parse_args()
    try:
        resultado = consolidar(args.relatorios)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.error(str(exc))
    print(json.dumps(resultado, ensure_ascii=False, allow_nan=False, indent=2))
    if not resultado["ultima_rodada_concluida"]:
        raise SystemExit(1)
