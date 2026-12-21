"""Confirmação interna proposta para séries longas. Nenhuma consulta sem --consultar."""

from argparse import ArgumentParser
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
import json
from math import fsum, isfinite
from pathlib import Path
import platform
import re
import sqlite3

from scripts import homologar_piloto as piloto
from scripts.consolidar_piloto import (
    conferir_evento, digest, efeito_por_evento, ler, resumir, verificar_codigo,
)
from scripts.planejar_validacao import DESENVOLVIMENTO, plano

VERSAO = "pantanal-2020-confirmacao-1"
CACHE = "46379f108467336db1e732b02038076b33a1f47cc0c053f8ba101786fd25409b.json"
PLANO = piloto.RAIZ / "docs/amostra_confirmacao_e5.json"
DIGEST = "ed0270fe82bf16f62dc11a4ec9afcad752957ed184b30d66608d5381a140a904"
EXTRAS = (
    "scripts/confirmar_e5.py", "scripts/planejar_validacao.py", "scripts/consolidar_piloto.py",
    "docs/PROTOCOLO_VALIDACAO_E5.md", "requirements-patches.txt", "burngeoflow/config.py",
)


def agora():
    return datetime.now(timezone.utc).isoformat()


def inventario(arquivo):
    doc = json.loads(arquivo.read_bytes())
    if digest(plano(doc)) != piloto.DIGEST:
        raise ValueError("Catálogo diferente do original do piloto")
    vetados = DESENVOLVIMENTO | {r["id"] for r in piloto.carregar()}
    restantes = [r for r in doc["eventos"] if r["id"] not in vetados]
    if len(restantes) != 2448 or len({r["id"] for r in restantes}) != 2448:
        raise ValueError("Universo de confirmação divergente")
    return restantes


def selecionar(restantes):
    def ordem(r):
        return sha256(f"{VERSAO}/{r['ano']}/{r['id']}".encode()).hexdigest()

    vetados = DESENVOLVIMENTO | {r["id"] for r in piloto.carregar()}
    aptos = [r for r in restantes if r["datas_distintas"] >= 25]
    ids = {r["id"] for r in aptos}
    if len(aptos) != 16 or len(ids) != 16 or ids & vetados or any(r["ano"] != 2020 for r in aptos):
        raise ValueError("Amostra inválida ou sobreposta aos casos anteriores")
    return [
        dict(id=r["id"], ano=r["ano"], rodada=1 + j // 4, datas_aoi=r["datas_distintas"],
             registros_aoi=r["registros_na_aoi"], inicio_aoi=r["primeira_data"],
             fim_aoi=r["ultima_data"], estrato="25-30" if r["datas_distintas"] <= 30 else "31+")
        for j, r in enumerate(sorted(aptos, key=ordem))
    ]


def amostra(arquivo=None):
    """Usa o registro fixo e, se disponível, reproduz a seleção no catálogo original."""
    d = json.loads(PLANO.read_bytes())
    if (digest(d) != DIGEST or d["plano_piloto"] != piloto.DIGEST or d["versao"] != VERSAO
            or d["desenvolvimento"] != sorted(DESENVOLVIMENTO)
            or d["piloto"] != sorted(c["id"] for c in piloto.carregar())):
        raise ValueError("Plano de confirmação alterado")
    candidatos = d["candidatos"]
    if arquivo is not None and candidatos != selecionar(inventario(arquivo)):
        raise ValueError("Seleção no catálogo diverge da amostra registrada")
    return candidatos


def extras():
    return {p: sha256((piloto.RAIZ / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for p in EXTRAS}


def ambiente():
    libs = ("numpy", "shapely", "pyproj", "earthengine-api", "python-dotenv", "ijson", "psutil", "pyshp")
    return dict(python=platform.python_version(), pacotes={n: version(n) for n in libs})


def manifesto(candidatos):
    return dict(
        versao=VERSAO, plano_piloto=piloto.DIGEST, amostra_sha256=DIGEST,
        codigo=piloto.assinatura(), extras=extras(),
        ambiente=ambiente(), candidatos=candidatos, congelado_utc=agora(),
        metodologia="patches-retro-1", esquema="indicadores-retro-3", validacao_externa=False,
    )


def interpretar(efeito):
    exclusoes = [v["mediana"] for v in efeito["retirando_um_evento"]]
    if not exclusoes:
        return "inconclusivo"
    valores = exclusoes + [efeito["mediana"]]
    if max(valores) < 0:
        return "vantagem_descritiva_consistente"
    if min(valores) > 0:
        return "piora_descritiva_consistente"
    return "inconclusivo"


def balanco(caminho, item):
    if piloto.hash_file(caminho) != item["sha256_indicadores"]:
        raise ValueError("Indicadores alterados")
    doc = json.loads(caminho.read_bytes())
    if doc["id_incendio"] != item["id"]:
        raise ValueError("Balanço de outro incêndio")
    nova, incorporada = "p2_incremento_nova_area_evento_km2", "p2_incremento_ja_queimado_km2"
    pares = [t for t in doc["transicoes"] if nova in t or incorporada in t]
    if len(pares) != item["datas_p2"] - 1:
        raise ValueError("Pares incompletos no balanço D-005")
    return dict(pares=len(pares),
                nova_km2=fsum(t[nova] for t in pares) if pares else None,
                incorporada_km2=fsum(t[incorporada] for t in pares) if pares else None)


def publicacao(base, item):
    if not re.fullmatch(r"[0-9a-f]{32}", item["publicacao"]):
        raise ValueError("Identificador de publicação inválido")
    eid = item["id"]
    raiz = base / str(eid) / "patches"
    pub = raiz / item["publicacao"]
    fonte = raiz / "aquisicao_p1"
    p1 = f"P1_componentes_{eid}.geojson"
    for arq, esperado in (
        (fonte / p1, item["sha256"]["fonte"]),
        (fonte / "brutos_gee" / p1, item["conferencia"]["sha256_bruto_original"]),
        (pub / p1, item["sha256"]["p1"]),
        (pub / f"P2_regiao_movel_{eid}.geojson", item["sha256"]["p2"]),
        (pub / "serie.csv", item["sha256"]["serie"]),
        (pub / f"BurnGeoFlow_{eid}.zip", item["sha256_zip"]),
    ):
        if piloto.hash_file(arq) != esperado:
            raise ValueError(f"Publicação ou aquisição alterada para {eid}")
    return balanco(pub / "indicadores-retro-3/indicadores.json", item)


def linha(item, candidato):
    resumo = conferir_evento(item, candidato)
    b = item["balanco_p2"]
    areas = (b["nova_km2"], b["incorporada_km2"])
    if b["pares"] == 0:
        validas = areas == (None, None)
    else:
        validas = all(v is not None and isfinite(v) and v >= 0 for v in areas)
    if b["pares"] != resumo["pares_p2"] or not validas:
        raise ValueError("Balanço P2 incoerente")
    if (item["inicio_p1"] > candidato["inicio_aoi"] or item["fim_p1"] < candidato["fim_aoi"]
            or resumo["diferenca_datas_aoi"] < 0
            or item["aquisicao"]["registros_fonte"] < candidato["registros_aoi"]):
        raise ValueError("O evento completo não cobre o recorte do catálogo")
    return resumo


def sintese(dados):
    tarefas = dados["manifesto"]["candidatos"]
    itens = dados["resultados"]
    if [i["id"] for i in itens] != [c["id"] for c in tarefas[:len(itens)]]:
        raise ValueError("Ordem divergente dos candidatos congelados")
    linhas = [linha(i, c) for i, c in zip(itens, tarefas)]
    resultado = dict(
        selecionados=len(tarefas), pendentes=[c["id"] for c in tarefas[len(itens):]],
        totais=resumir(linhas), lotes_concluidos=len(itens) // 4,
        por_lote={str(n): resumir([r for r in linhas if r["rodada"] == n]) for n in range(1, 5)},
        por_estrato={e: resumir([r for r in linhas if r["estrato"] == e]) for e in ("25-30", "31+")},
        conclusao="pendente",
    )
    if not resultado["pendentes"] and not dados.get("interrupcao"):
        resultado["primario"] = efeito_por_evento(linhas)
        resultado["secundarios"] = {ref: efeito_por_evento(linhas, ref) for ref in ("media", "p1")}
        resultado["conclusao"] = interpretar(resultado["primario"])
    return resultado


def salvar(destino, dados):
    dados["resumo"] = sintese(dados)
    dados["atualizado_utc"] = agora()
    piloto.gravar(destino, {**dados, "sha256_relatorio": digest(dados)})


def conferir(arquivo, candidatos, base=None):
    """Sem base, confere o relatório transportado sem exigir os arquivos de origem."""
    dados = ler(arquivo)
    m = dados["manifesto"]
    verificar_codigo(m["codigo"])
    if (dados["sha256_manifesto"] != digest(m) or m["versao"] != VERSAO
            or m["plano_piloto"] != piloto.DIGEST or m["extras"] != extras()
            or m["validacao_externa"] is not False or m["metodologia"] != "patches-retro-1"
            or m["esquema"] != "indicadores-retro-3" or m["amostra_sha256"] != DIGEST
            or m["candidatos"] != candidatos
            or dados["resumo"] != sintese(dados)):
        raise ValueError("Manifesto, código ou síntese divergente")
    if base is not None:
        if json.loads((base / "confirmacao_e5/manifesto.json").read_bytes()) != m:
            raise ValueError("Manifesto inicial modificado")
        if m["ambiente"] != ambiente() or m["codigo"] != piloto.assinatura():
            raise ValueError("Ambiente ou código de origem mudou desde o congelamento")
        for item in dados["resultados"]:
            if publicacao(base, item) != item["balanco_p2"]:
                raise ValueError("Balanço alterado")
    return dados


def executar(base, arquivo, *, congelar=False, lote=None, consultar=False, retomar=False):
    if congelar:
        if lote is not None or consultar or retomar:
            raise ValueError("O congelamento é separado da aquisição")
    elif lote not in (1, 2, 3, 4):
        raise ValueError("Indique um único lote de 1 a 4")
    candidatos = amostra(arquivo)
    pasta = base / "confirmacao_e5"
    destino = pasta / "confirmacao.json"
    inicial = pasta / "manifesto.json"
    trava = base / "homologacao_piloto"
    trava.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(trava / "controle.sqlite3", timeout=0)) as db:
        db.execute("BEGIN IMMEDIATE")
        if congelar:
            if destino.exists() or inicial.exists():
                raise ValueError("O manifesto já foi congelado. Preserve a execução existente")
            m = manifesto(candidatos)
            # Não consultar produtos anteriores para montar a amostra.
            if any((base / str(c["id"]) / "patches").exists() for c in m["candidatos"]):
                raise ValueError("Há dados anteriores de um candidato. Revise a independência da amostra")
            pasta.mkdir(parents=True, exist_ok=True)
            dados = dict(manifesto=m, sha256_manifesto=digest(m), resultados=[], historico=[])
            piloto.gravar(inicial, m)
            salvar(destino, dados)
            return dados
        if not destino.exists():
            raise ValueError("Aprove o protocolo e congele o manifesto antes do primeiro lote")
        dados = conferir(destino, candidatos, base)
        inicio = len(dados["resultados"])
        if inicio >= 4 * lote:
            return dados
        if inicio < 4 * (lote - 1):
            raise ValueError("Lote anterior incompleto")
        if "interrupcao" in dados:
            if not retomar:
                raise ValueError("Revise a interrupção antes de usar --retomar no mesmo lote")
            dados["historico"].append(dados.pop("interrupcao"))
        for c in candidatos[inicio:4*lote]:
            eid = c["id"]
            print("Conferindo lote", lote, "evento", eid, flush=True)
            custo = {}
            # Uma queda abrupta deixa o ID em análise registrado antes da consulta.
            etapa = "aquisicao_processamento_auditoria"
            dados["interrupcao"] = dict(id=eid, lote=lote, inicio_utc=agora(),
                                        tipo="iniciada", etapa=etapa, consulta_permitida=consultar)
            salvar(destino, dados)
            try:
                i = piloto.medir(base, eid, consultar, custo)
                etapa = "conferencia"
                i.update(custo)
                i["diferenca_datas_aoi"] = i["datas_p1"] - c["datas_aoi"]
                if i["falhas"]:
                    dados["interrupcao"].update(falhas=i["falhas"], campos=i["falhas_por_campo"])
                conferir_evento(i, c)
                etapa = "publicacao_e_balanco"
                i["balanco_p2"] = publicacao(base, i)
                linha(i, c)
            except (Exception, KeyboardInterrupt) as exc:
                dados["interrupcao"].update(tipo=type(exc).__name__, etapa=etapa, fim_utc=agora(), **custo)
                salvar(destino, dados)
                raise
            dados["resultados"].append(i)
            del dados["interrupcao"]
            salvar(destino, dados)
        return dados


def main():
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("--base", type=Path, default=piloto.RAIZ / "execucoes")
    ap.add_argument("--catalogo", type=Path, help="Cópia do catálogo original do piloto")
    acao = ap.add_mutually_exclusive_group(required=True)
    acao.add_argument("--diagnostico", action="store_true", help="Verificar a amostra e o catálogo disponível")
    acao.add_argument("--congelar", action="store_true", help="Registrar código e ambiente sem GEE")
    acao.add_argument("--lote", type=int, choices=(1, 2, 3, 4), help="Processar até quatro casos")
    acao.add_argument("--conferir", type=Path, help="Conferir relatório transportado sem GEE")
    ap.add_argument("--consultar", action="store_true", help="Permitir GEE somente no lote indicado")
    ap.add_argument("--retomar", action="store_true", help="Repetir o ID interrompido após revisão")
    args = ap.parse_args()
    cache = args.base / "catalogo_globfire" / CACHE
    arquivo = args.catalogo or (cache if cache.exists() else None)
    if not args.lote and (args.consultar or args.retomar):
        ap.error("--consultar e --retomar exigem --lote")
    try:
        if args.diagnostico:
            candidatos = amostra(arquivo)
            print("Amostra SHA-256", DIGEST)
            print("Catálogo original conferido" if arquivo else "Somente plano registrado. Catálogo ausente.")
            for n in range(1, 5):
                print("Lote", n, [c["id"] for c in candidatos if c["rodada"] == n])
            return
        if args.conferir:
            d = conferir(args.conferir, amostra(arquivo))
            print(json.dumps(d["resumo"], indent=2, ensure_ascii=False))
            return
        d = executar(args.base, arquivo, congelar=args.congelar, lote=args.lote,
                     consultar=args.consultar, retomar=args.retomar)
        print("Manifesto SHA-256", d["sha256_manifesto"])
        print("Conferidos", len(d["resultados"]), "de 16.", "Lotes completos", d["resumo"]["lotes_concluidos"])
        print("Relatório", args.base / "confirmacao_e5" / "confirmacao.json")
    except sqlite3.OperationalError as exc:
        if exc.sqlite_errorcode in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
            ap.error("Outra rodada em execução nessa pasta")
        raise
    except (ValueError, OSError, RuntimeError, KeyError) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    main()
