"""Homologa o catálogo e uma rodada de quatro IDs. Sem --consultar usa apenas dados locais."""

from argparse import ArgumentParser
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from tempfile import NamedTemporaryFile
from threading import Event, Thread
from time import monotonic
from zipfile import ZipFile

import psutil

from burngeoflow.aquisicao.limites_ibge import resolver_uf_ou_brasil
from burngeoflow.config import carregar_configuracao_gee
from burngeoflow.analises.retomada import codigo
from executar_pipeline import main as pipeline
from scripts.auditar_formulas_retro import audit, hash_file
from scripts.auditar_linhagens_retro import auditar as linhagens
from scripts.auditar_patches_publicados import auditar as patches
from scripts.avaliar_tr_igt_retro import avaliar
from scripts.conferir_aquisicao_gravada import conferir
from scripts.homologar_catalogo import homologar
from scripts.planejar_validacao import DESENVOLVIMENTO
from scripts.sensibilidade_bic_p1 import sensibilidade

RAIZ = Path(__file__).resolve().parents[1]
PLANO = RAIZ / "docs/candidatos_e5.json"
DIGEST = "9658a2eacfad5eefe32c5603b685087790e75c6bacd7d49b3430e815b6162e8c"
# Desenho de teste explícito, não representa um limite administrativo.
DESENHO = dict(
    origem="Polígono de teste do catálogo em WGS84",
    geometria={
        "type": "Polygon",
        "coordinates": [
            [
                [-57.6, -19.6],
                [-56.9, -19.4],
                [-57.2, -18.9],
                [-57.7, -19.1],
                [-57.6, -19.6],
            ]
        ],
    },
)


def carregar():
    doc = json.loads(PLANO.read_bytes())
    if sha256(json.dumps(doc, sort_keys=True).encode()).hexdigest() != DIGEST:
        raise ValueError(
            "O plano mudou. Revise e versione o piloto antes da aquisição."
        )
    return doc["candidatos"]


def gravar(destino, valor):
    dados = json.dumps(valor, ensure_ascii=False, allow_nan=False, indent=2)
    with NamedTemporaryFile(
        dir=destino.parent, mode="w", encoding="utf8", delete=False
    ) as f:
        f.write(dados)
        nome = Path(f.name)
    try:
        nome.replace(destino)
    finally:
        nome.unlink(missing_ok=True)


def relatorio(pasta, origem, eid):
    arq = pasta / "indicadores-retro-3/indicadores.json"
    doc = json.loads(arq.read_bytes())
    meta = json.loads((pasta / "manifesto.json").read_bytes())
    if doc["id_incendio"] != eid or meta["id_incendio"] != eid:
        raise ValueError("ID incompatível com o piloto")
    pacote = pasta / f"BurnGeoFlow_{eid}.zip"
    with ZipFile(pacote) as z:
        if z.testzip() or sha256(
            z.read("indicadores-retro-3/indicadores.json")
        ).hexdigest() != hash_file(arq):
            raise ValueError("ZIP inconsistente")
        for nome in (f"P1_componentes_{eid}.geojson", f"P2_regiao_movel_{eid}.geojson",
                     "serie.csv", "manifesto.json"):
            if sha256(z.read(nome)).hexdigest() != hash_file(pasta / nome):
                raise ValueError(f"ZIP diverge da publicação em {nome}")
    a = patches(pasta, origem)
    b = linhagens(pasta, arq)
    c = audit(pasta, doc)
    falhas = len(a["falhas"]) + len(b["falhas"]) + c["falhas"]
    if not c["documento_assinado"]:
        raise ValueError("Indicadores sem assinatura de entradas")
    s = doc["serie"]
    reprs = [
        x["representatividade_p2_pct"]
        for x in s
        if x["representatividade_p2_pct"] is not None
    ]
    return dict(
        id=eid,
        status="divergente" if falhas else "conferido",
        falhas=falhas,
        ambiente=doc["ambiente"],
        sha256=a["hashes"],
        sha256_indicadores=hash_file(arq),
        sha256_zip=hash_file(pacote),
        publicacao=pasta.name,
        inicio_p1=s[0]["data"],
        fim_p1=s[-1]["data"],
        metodologia=meta["versao"],
        versao=doc["versao"],
        datas_p1=a["datas_p1"],
        datas_p2=a["datas_p2"],
        registros_componentes=a["componentes_data"],
        area_final_km2=float(s[-1]["total_km2"]),
        max_patches=max(int(r["patches"]) for r in s),
        forma_final=s[-1]["p2_indice_forma"],
        menor_representatividade_pct=min(reprs) if reprs else None,
        grafo=b["totais_eventos"],
        reparos_projecao=doc["reparos_projecao"],
        empates=a["empates_para_revisao"],
        residuos=a["residuos_max_m2"],
        verificacoes=c["verificacoes"],
        falhas_por_campo=c["falhas_por_campo"],
        avaliacao=avaliar(doc),
        segmentacao=sensibilidade(pasta),
    )


def evento(base, eid, remoto):
    if eid in DESENVOLVIMENTO:
        raise ValueError("Evento de desenvolvimento não permitido no piloto")
    raiz = base / str(eid)
    pasta = raiz / "patches"
    aquisicao = pasta / "aquisicao_p1"
    origem = aquisicao / f"P1_componentes_{eid}.geojson"

    def publicacoes():
        return [
            z.parent
            for z in pasta.glob(f"*/BurnGeoFlow_{eid}.zip")
            if len(z.parent.name) == 32
            and (z.parent / "indicadores-retro-3/indicadores.json").is_file()
        ]

    modo = "publicacao"
    candidatas = publicacoes()
    if not candidatas:
        if origem.is_file():
            modo = "local"
        elif (aquisicao / "brutos_gee" / origem.name).is_file():
            modo = "brutos"
        elif (aquisicao / f"aquisicao_{eid}.json").exists():
            raise ValueError("Aquisição anterior sem arquivos. Preserve o histórico para revisão")
        elif remoto:
            modo = "gee"
        else:
            raise FileNotFoundError("Sem P1 local do piloto")
        if pipeline(
            [
                "--id",
                str(eid),
                "--patches",
                "--origem",
                modo,
                "--ano",
                "2020",
                "--saida",
                str(raiz),
            ]
        ):
            raise RuntimeError("Falha no pipeline do piloto")
        candidatas = publicacoes()
    if len(candidatas) != 1:
        raise ValueError("Publicação do piloto ausente ou ambígua")
    pasta_pub = candidatas[0]
    resultado = relatorio(pasta_pub, origem, eid)
    prov = json.loads((aquisicao / f"aquisicao_{eid}.json").read_bytes())
    if (
        prov["id_incendio"] != eid
        or prov["ano_dataset"] != 2020
        or prov["datas"] != resultado["datas_p1"]
        or prov["colecao"] != "JRC/GWIS/GlobFire/v2/DailyPerimeters/2020"
    ):
        raise ValueError("Origem ou datas incompatíveis")
    resultado["modo"] = modo
    resultado["conferencia"] = conferir(aquisicao, eid)
    resultado["aquisicao"] = {
        k: prov[k]
        for k in (
            "colecao",
            "registros_fonte",
            "estrategia_gee",
            "pagina",
            "momento_utc",
        )
    }
    return resultado


REGIOES = ("UF:MS", "Brasil", "desenho")


def assinatura():
    versoes = codigo()
    for path in [
        Path(__file__), RAIZ / "executar_pipeline.py",
        RAIZ / "burngeoflow/analises/segmentacao_bic_retro.py",
        RAIZ / "burngeoflow/processamento/patches.py",
        *sorted((RAIZ / "burngeoflow/aquisicao").glob("*.py")),
        *(RAIZ / "scripts" / (nome + ".py") for nome in (
            "auditar_formulas_retro", "auditar_linhagens_retro", "auditar_patches_publicados",
            "avaliar_tr_igt_retro", "conferir_aquisicao_gravada", "homologar_catalogo",
            "comparar_bic_p1", "sensibilidade_bic_p1",
        )),
    ]:
        versoes[path.relative_to(RAIZ).as_posix()] = hash_file(path)
    return versoes


def registrar(destino, dados):
    itens = [i for i in dados["resultados"] if i["status"] == "conferido"]
    dados["cobertura"] = dict(
        selecionados=len(dados["candidatos"]),
        conferidos=len(itens),
        pares_p2=sum(i["avaliacao"]["pares_p2"] for i in itens),
        pares_direcionais=sum(i["avaliacao"]["tr_igt"]["n"] for i in itens),
    )
    dados["atualizado_utc"] = datetime.now(timezone.utc).isoformat()
    gravar(destino, {**dados, "sha256_relatorio": sha256(
        json.dumps(dados, sort_keys=True).encode()).hexdigest()})


def ler_rodada(pasta, numero, candidatos):
    d = json.loads((pasta / f"rodada-{numero}.json").read_bytes())
    esperado = [i for i in candidatos if i["rodada"] == numero]
    recebido = d.pop("sha256_relatorio", None)
    if (
        recebido != sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()
        or d.get("plano_sha256") != DIGEST or d.get("rodada") != numero
        or d.get("candidatos") != esperado
    ):
        raise ValueError("Plano ou integridade do relatório divergente")
    if d["concluida"]:
        if [i["id"] for i in d["resultados"]] != [i["id"] for i in esperado] or any(
            i["status"] != "conferido" or i["falhas"] for i in d["resultados"]
        ):
            raise ValueError("Resultados ausentes ou divergentes")
        if numero == 1 and set(d["catalogo"]) != set(REGIOES):
            raise ValueError("Catálogo incompleto")
        for i in d["resultados"]:
            eid = i["id"]
            raiz = pasta.parent / str(eid) / "patches"
            pub = raiz / i["publicacao"]
            if not pub.name.isalnum() or len(pub.name) != 32 or pub.parent != raiz:
                raise ValueError("Publicação inválida")
            arquivos = {
                raiz / "aquisicao_p1" / f"P1_componentes_{eid}.geojson": i["sha256"]["fonte"],
                pub / f"BurnGeoFlow_{eid}.zip": i["sha256_zip"],
                pub / "indicadores-retro-3/indicadores.json": i["sha256_indicadores"],
                pub / f"P1_componentes_{eid}.geojson": i["sha256"]["p1"],
                pub / f"P2_regiao_movel_{eid}.geojson": i["sha256"]["p2"],
                pub / "serie.csv": i["sha256"]["serie"],
            }
            if any(hash_file(p) != h for p, h in arquivos.items()):
                raise ValueError(f"Publicação modificada para {eid}")
    return d


def medir(base, eid, remoto, custo):
    fim = Event()
    proc = psutil.Process()
    inicio = monotonic()

    def amostrar():
        while True:
            custo["pico_rss_amostrado_bytes"] = max(
                custo.get("pico_rss_amostrado_bytes", 0), proc.memory_info().rss
            )
            if fim.wait(0.2):
                return

    thread = Thread(target=amostrar, daemon=True)
    thread.start()
    try:
        return evento(base, eid, remoto)
    finally:
        fim.set()
        thread.join()
        custo["segundos"] = monotonic() - inicio


def executar(base, rodada, remoto):
    if rodada not in (1, 2, 3):
        raise ValueError("Rodada fora do plano")
    candidatos = carregar()
    pasta = base / "homologacao_piloto"
    pasta.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(pasta / "controle.sqlite3", timeout=0)) as db:
        db.execute("BEGIN IMMEDIATE")
        destino = pasta / f"rodada-{rodada}.json"
        versoes = assinatura()
        for numero in range(1, rodada):
            anterior = ler_rodada(pasta, numero, candidatos)
            if not anterior["concluida"] or anterior["codigo"] != versoes:
                raise ValueError("Rodada anterior incompleta ou código alterado")
        tarefas = [r for r in candidatos if r["rodada"] == rodada]
        dados = dict(
            rodada=rodada,
            plano_sha256=DIGEST,
            validacao_externa=False,
            codigo=versoes,
            inicio_utc=datetime.now(timezone.utc).isoformat(),
            concluida=False,
            candidatos=tarefas,
            resultados=[],
            catalogo={},
        )
        if destino.exists():
            anterior = ler_rodada(pasta, rodada, candidatos)
            if anterior["codigo"] != versoes:
                raise ValueError("Código mudou. Revise os resultados antes de retomar")
            if anterior["concluida"]:
                print("Rodada já concluída", destino)
                return anterior
            copia = pasta / f"anterior-{rodada}-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S%f')}.json"
            copia.write_bytes(destino.read_bytes())
            dados["catalogo"] = anterior["catalogo"]
        registrar(destino, dados)
        etapa = "inicializacao"
        custo = {}
        try:
            if remoto:
                carregar_configuracao_gee()
            if rodada == 1:
                for nome in REGIOES:
                    etapa = nome
                    cache = pasta / "catalogo"
                    consultar = remoto and nome not in dados["catalogo"]
                    if nome == "desenho":
                        area = DESENHO
                    elif consultar:
                        area = resolver_uf_ou_brasil(nome, cache / "limites")
                    else:
                        arquivo = "uf_ms" if nome == "UF:MS" else "brasil"
                        area = json.loads(
                            (cache / "limites" / f"malha_ibge_2024_{arquivo}.json").read_bytes()
                        )
                    print("Verificando catálogo", nome, flush=True)
                    resultado = homologar(cache, area, "2020-09-01", "2020-09-01", consultar)
                    if nome in dados["catalogo"]:
                        anterior = dados["catalogo"][nome]
                        if any(resultado[k] != anterior[k] for k in resultado if k != "origem"):
                            raise ValueError("Cache do catálogo diverge do relatório")
                    else:
                        dados["catalogo"][nome] = resultado
                    registrar(destino, dados)
            for r in tarefas:
                etapa = str(r["id"])
                custo = {}
                print("Verificando evento", etapa, flush=True)
                item = medir(base, r["id"], remoto, custo)
                item.update(custo)
                item["diferenca_datas_aoi"] = item["datas_p1"] - r["datas_aoi"]
                dados["resultados"].append(item)
                registrar(destino, dados)
                if item["falhas"]:
                    raise ValueError("Auditoria encontrou divergências")
            dados["concluida"] = len(dados["resultados"]) == 4
            registrar(destino, dados)
            print("Relatório da rodada", destino)
            return dados
        except (Exception, KeyboardInterrupt) as exc:
            dados["interrupcao"] = dict(etapa=etapa, tipo=type(exc).__name__, **custo)
            registrar(destino, dados)
            raise


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("--base", type=Path, default=RAIZ / "execucoes")
    ap.add_argument("--rodada", type=int, choices=(1, 2, 3), default=1)
    ap.add_argument(
        "--consultar",
        action="store_true",
        help="Permite consultas de catálogo e aquisição de novos P1 no GEE",
    )
    args = ap.parse_args()
    try:
        executar(args.base, args.rodada, args.consultar)
    except sqlite3.OperationalError as exc:
        if exc.sqlite_errorcode in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
            ap.error("Já existe outra rodada em execução nessa pasta.")
        raise
    except (ValueError, FileNotFoundError, RuntimeError) as exc:
        ap.error(str(exc))
