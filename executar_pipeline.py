"""BurnGeoFlow processa perímetros acumulados locais ou adquiridos pelo GEE.

Use --patches para P1 conectado, P2 retrospectivo e indicadores do Atlas.
Sem --patches, executa o fluxo histórico.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from threading import Thread
from time import monotonic

ROOT = Path(__file__).resolve().parent


class ErroPipeline(RuntimeError):
    pass


@dataclass(frozen=True)
class Etapa:
    nome: str
    comando: list[str]
    artefatos: tuple[Path, ...]
    stdout_json: Path | None = None



# Dependências de código diretamente relevantes para cada etapa. O hash só
# invalida as etapas afetadas; alterações nos GeoJSONs já invalidam a execução
# por SHA-256 em preparar_dados. Relatórios de etapas subsequentes também são
# invalidados quando uma etapa anterior é efetivamente reexecutada.
FONTES_ETAPAS = {
    "validar": ("validacao/produtos.py",),
    "auditar": ("validacao/espacial.py",),
    "regularizar_diagnostico": ("validacao/regularizacao.py",),
    "paisagem": ("analises/paisagem.py",),
    "linhagens": ("processamento/linhagens.py", "analises/paisagem.py"),
    "tr_igt": (
        "analises/tr_igt.py", "analises/regioes_moveis.py",
        "analises/incrementos.py", "analises/paisagem.py",
        "validacao/topologia_p2.py",
    ),
    "integrar": (
        "analises/integracao.py", "analises/paisagem.py",
        "validacao/topologia_p2.py",
    ),
    "robustez": (
        "validacao/robustez.py", "analises/integracao.py",
        "analises/paisagem.py", "validacao/topologia_p2.py",
    ),
}


def assinatura_codigo(nome_etapa: str) -> str:
    """Fingerprint das rotinas científicas determinantes para o reuso."""
    h = sha256()
    for caminho_relativo in FONTES_ETAPAS[nome_etapa]:
        caminho = ROOT / "burngeoflow" / caminho_relativo
        h.update(caminho_relativo.encode("utf-8") + b"\0")
        h.update(caminho.read_bytes())
    return h.hexdigest()


def agora() -> str:
    return datetime.now(timezone.utc).isoformat()


def digest(path: Path) -> str:
    h = sha256()
    with path.open("rb") as f:
        for bloco in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloco)
    return h.hexdigest()


def salvar_json(path: Path, dados: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(dados, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    tmp.replace(path)


def preparar_dados(id_: int, pasta: Path, p1_arg: Path | None,
                   p2_arg: Path | None, baixar_exemplo: bool) -> tuple[Path, Path, dict]:
    if (p1_arg is None) != (p2_arg is None):
        raise ErroPipeline("--p1 e --p2 devem ser usados juntos.")
    origem = ROOT / "dados" / f"estudo_caso_{id_}"
    p1 = (p1_arg or origem / f"P1_componentes_{id_}.geojson").resolve()
    p2 = (p2_arg or origem / f"P2_regiao_movel_{id_}.geojson").resolve()
    if baixar_exemplo:
        if id_ != 24340828 or p1_arg is not None:
            raise ErroPipeline("--baixar-exemplo é exclusivo do ID 24340828 sem --p1/--p2.")
        from burngeoflow.aquisicao.dados_referencia import baixar_referencia
        baixar_referencia(origem)
    faltam = [str(p) for p in (p1, p2) if not p.is_file()]
    if faltam:
        raise ErroPipeline("GeoJSON não encontrado: " + ", ".join(faltam)
                           + ". Informe --p1/--p2 ou use --baixar-exemplo.")
    local = pasta / "dados" / f"estudo_caso_{id_}"
    local.mkdir(parents=True, exist_ok=True)
    destinos = []
    for entrada, nome in (
        (p1, f"P1_componentes_{id_}.geojson"),
        (p2, f"P2_regiao_movel_{id_}.geojson")
    ):
        destino = local / nome
        if destino.resolve() != entrada:
            if not destino.is_file() or digest(destino) != digest(entrada):
                shutil.copy2(entrada, destino)
        destinos.append(destino)
    a, b = destinos
    return a, b, {"p1": digest(a), "p2": digest(b)}


def definir_etapas(id_: int, raiz: Path, p1: Path, p2: Path) -> tuple[Etapa, ...]:
    dirs = {n: raiz / "resultados" / f"etapa{n}" for n in range(1, 7)}
    def py(modulo: str) -> list[str]:
        return [sys.executable, "-m", f"burngeoflow.{modulo}"]
    e1, e2, e3, e4, e5, e6 = [dirs[n] for n in range(1, 7)]
    return (
        Etapa("validar", py("validacao.produtos") + [str(p1), str(p2)],
              (e1 / f"validacao_{id_}.json",), e1 / f"validacao_{id_}.json"),
        Etapa("auditar", py("validacao.espacial") + [str(p1), str(p2),
              "--saida-json", str(e1 / f"auditoria_{id_}.json")],
              (e1 / f"auditoria_{id_}.json",)),
        Etapa("regularizar_diagnostico", py("validacao.regularizacao") +
              [str(p1), str(p2), "--saida-json", str(e1 / f"regularizacao_{id_}.json")],
              (e1 / f"regularizacao_{id_}.json",)),
        Etapa("paisagem", py("analises.paisagem") +
              [str(p1), "--saida", str(e2)],
              (e2 / f"metricas_patches_{id_}.csv",
               e2 / f"metricas_temporais_{id_}.csv",
               e2 / f"sensibilidade_contato_{id_}.csv",
               e2 / f"resumo_metricas_{id_}.json")),
        Etapa("linhagens", py("processamento.linhagens") +
              [str(p1), "--saida", str(e3)],
              (e3 / f"resumo_transicoes_{id_}.csv",
               e3 / f"linhagens_patches_{id_}.csv",
               e3 / f"vinculos_temporais_{id_}.csv",
               e3 / f"eventos_topologicos_{id_}.csv",
               e3 / f"convergencias_para_qgis_{id_}.geojson",
               e3 / f"resumo_linhagens_{id_}.json")),
        Etapa("tr_igt", py("analises.tr_igt") +
              [str(p1), str(p2), "--saida", str(e4)],
              (e4 / f"indicadores_regiao_{id_}.csv",
               e4 / f"pontos_representativos_{id_}.csv",
               e4 / f"segmentos_trajetorias_{id_}.csv",
               e4 / f"verificacao_rastreamento_{id_}.csv",
               e4 / f"cinco_trajetorias_{id_}.geojson",
               e4 / f"incrementos_temporais_{id_}.csv",
               e4 / f"componentes_incrementos_{id_}.csv",
               e4 / f"geometrias_incrementos_{id_}.geojson",
               e4 / f"comparacao_tr_igt_{id_}.csv",
               e4 / f"componentes_reducao_{id_}.csv",
               e4 / f"resumo_regiao_movel_{id_}.json",
               e4 / f"resumo_incrementos_{id_}.json",
               e4 / f"resumo_consolidado_tr_igt_{id_}.json")),
        Etapa("integrar", py("analises.integracao") +
              ["--id", str(id_), "--raiz", str(raiz), "--saida", str(e5)],
              (e5 / f"serie_diaria_integrada_{id_}.csv",
               e5 / f"transicoes_integradas_{id_}.csv",
               e5 / f"fases_descritivas_{id_}.csv",
               e5 / f"relatorio_interpretativo_{id_}.md",
               e5 / f"resumo_etapa5_{id_}.json",
               e5 / f"auditoria_p1_sobreposicoes_{id_}.json")),
        Etapa("robustez", py("validacao.robustez") +
              ["--id", str(id_), "--raiz", str(raiz), "--saida", str(e6)],
              (e6 / f"resumo_validacao_{id_}.json",
               e6 / f"relatorio_validacao_{id_}.md")),
    )


def executar(id_: int, *, saida: Path, p1: Path | None = None, p2: Path | None = None,
            baixar_exemplo: bool = False, refazer: bool = False,
            origem: str = "GeoJSON local") -> dict:
    if id_ <= 0:
        raise ErroPipeline("ID deve ser positivo.")
    raiz = saida.resolve()
    raiz.mkdir(parents=True, exist_ok=True)
    a, b, hashes = preparar_dados(id_, raiz, p1, p2, baixar_exemplo)
    manifesto_path = raiz / "execucao.json"
    anterior = {}
    if manifesto_path.is_file():
        try:
            anterior = json.loads(manifesto_path.read_text(encoding="utf8"))
        except (OSError, ValueError) as exc:
            raise ErroPipeline(f"Manifesto inválido: {exc}") from exc
        if anterior.get("id_incendio") != id_:
            raise ErroPipeline("Pasta já utilizada por outro incêndio.")
    etapas_anteriores = (
        anterior.get("etapas", {})
        if anterior.get("entradas_sha256") == hashes and not refazer else {}
    )
    manifesto = {
        "software": "BurnGeoFlow", "versao": "7.1.0",
        "metodologia_aplicada": "p1_legado_p2_progressivo",
        "compativel_metodologia_nova": False,
        "id_incendio": id_, "origem": origem,
        "entradas_sha256": hashes, "inicio_utc": agora(),
        "ressalva": "Auditoria geométrica interna, não validação física por sensores.",
        "etapas": etapas_anteriores,
    }
    salvar_json(manifesto_path, manifesto)
    logs = raiz / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    print(
        "[AVISO] Este é o pipeline legado (P1 não conectado por contato, "
        "P2 progressivo). A nova metodologia D-001/D-002 permanece "
        "em integração. Resultados deste fluxo não equivalem à v2.",
        flush=True,
    )
    etapas = definir_etapas(id_, raiz, a, b)
    predecessora_reexecutada = False
    for indice, etapa in enumerate(etapas):
        estado = manifesto["etapas"].get(etapa.nome, {})
        assinatura_atual = assinatura_codigo(etapa.nome)
        assinatura_anterior = estado.get("codigo_sha256")
        # Registros sem assinatura não provam correspondência de código.
        # Evitar aceitar artefatos antigos como reproduzíveis por existência.
        codigo_compativel = assinatura_anterior == assinatura_atual
        # Uma etapa posterior nunca pode reutilizar dados quando qualquer
        # predecessora foi reexecutada na execução atual.
        pode_reutilizar = (
            not refazer and not predecessora_reexecutada
            and codigo_compativel and estado.get("status") == "concluido"
            and all(f.is_file() and f.stat().st_size > 0
                    for f in etapa.artefatos)
        )
        if pode_reutilizar:
            print(f"[REUSO] {etapa.nome}", flush=True)
            continue
        if not predecessora_reexecutada:
            # Grave a invalidação antes de modificar artefatos. Ela precisa
            # sobreviver a uma interrupção entre dois estágios concluídos.
            for dependente in etapas[indice:]:
                manifesto["etapas"].pop(dependente.nome, None)
            salvar_json(manifesto_path, manifesto)
            predecessora_reexecutada = True
        print(f"[EXEC] {etapa.nome}", flush=True)
        inicio_etapa = monotonic()
        for arquivo in etapa.artefatos:
            arquivo.parent.mkdir(parents=True, exist_ok=True)
            if arquivo.is_file():
                arquivo.unlink()  # Evita aceitar arquivo antigo se a etapa nao escrever novo.
        # Força a mesma codificação na origem e no leitor, inclusive no Windows.
        ambiente = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        # stdout continua separado (algumas etapas produzem JSON).
        if etapa.nome == "regularizar_diagnostico":
            stderr_linhas = []
            with subprocess.Popen(etapa.comando, cwd=ROOT, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True, env=ambiente,
                                  encoding="utf-8", errors="replace") as proc:
                def acompanhar():
                    for linha in proc.stderr:
                        stderr_linhas.append(linha)
                        try:
                            print(linha.rstrip(), flush=True)
                        except UnicodeEncodeError:
                            # Não abandonar a drenagem do pipe por falha de exibição.
                            cod = sys.stdout.encoding or "ascii"
                            print(linha.rstrip().encode(cod, errors="backslashreplace").decode(cod), flush=True)
                        except OSError:
                            # O consumidor do terminal pode ter fechado; continue drenando.
                            pass
                leitor = Thread(target=acompanhar)
                leitor.start()
                stdout = proc.stdout.read()
                leitor.join()
                codigo = proc.wait()
            resultado = subprocess.CompletedProcess(etapa.comando, codigo, stdout,
                                                    "".join(stderr_linhas))
        else:
            resultado = subprocess.run(
                etapa.comando, cwd=ROOT, capture_output=True, env=ambiente,
                text=True, encoding="utf-8", errors="replace", check=False
            )
        (logs / f"{etapa.nome}.log").write_text(
            "COMANDO: " + " ".join(etapa.comando) +
            "\n\nSTDOUT:\n" + resultado.stdout +
            "\n\nSTDERR:\n" + resultado.stderr, encoding="utf8"
        )
        erro_json = None
        if resultado.returncode == 0 and etapa.stdout_json is not None:
            try:
                salvar_json(etapa.stdout_json, json.loads(resultado.stdout))
            except (TypeError, ValueError) as exc:
                erro_json = str(exc)
        faltantes = [str(p) for p in etapa.artefatos
                    if not p.is_file() or p.stat().st_size == 0]
        duracao_s = round(monotonic() - inicio_etapa, 3)
        if resultado.returncode != 0 or faltantes or erro_json:
            manifesto["etapas"][etapa.nome] = {
                "status": "falha", "codigo": resultado.returncode,
                "faltantes": faltantes, "erro_json": erro_json,
                "duracao_s": duracao_s,
            }
            salvar_json(manifesto_path, manifesto)
            # Não esconder a causa real atrás de uma mensagem genérica.
            # O log integral continua disponível para investigar o histórico.
            mensagens = [linha.strip() for linha in resultado.stderr.splitlines()
                         if linha.strip()]
            detalhe = (mensagens[-1] if mensagens
                       else erro_json or
                       (f"artefatos ausentes: {', '.join(faltantes)}"
                        if faltantes else f"código de saída {resultado.returncode}"))
            raise ErroPipeline(
                f"Falha em '{etapa.nome}': {detalhe}. "
                f"Log: {logs / (etapa.nome + '.log')}"
            )
        manifesto["etapas"][etapa.nome] = {
            "status": "concluido",
            "artefatos": [str(p.relative_to(raiz)) for p in etapa.artefatos],
            "codigo_sha256": assinatura_atual,
            "fim_utc": agora(),
            "duracao_s": duracao_s,
        }
        salvar_json(manifesto_path, manifesto)
        print(f"[OK] {etapa.nome} ({duracao_s:.3f} s)", flush=True)
    manifesto["fim_utc"] = agora()
    salvar_json(manifesto_path, manifesto)
    print(f"[CONCLUIDO] {raiz}")
    return manifesto


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--id", type=int, required=True, help="ID numérico GlobFire")
    ap.add_argument(
        "--origem", choices=("auto", "local", "gee", "brutos"), default="auto",
        help="auto: usa GeoJSON local ou consulta GEE; brutos: revalida cache sem GEE",
    )
    ap.add_argument("--ano", type=int,
                    help="Ano da coleção GlobFire (2001-2020); acelera busca no GEE")
    ap.add_argument("--projeto", type=str,
                    help="ID do projeto Google Cloud (ou EE_PROJECT_ID no .env)")
    ap.add_argument("--autenticar", action="store_true",
                    help="Solicita login OAuth antes da consulta ao GEE")
    ap.add_argument("--pagina-gee", type=int, default=50,
                    help="Número de feições por página na exportação GEE")
    ap.add_argument("--modo-gee", choices=("auto", "interativo", "lote"), default="auto",
                    help="auto: lote para >=20 datas ou fallback por timeout; "
                         "lote: tarefas batch em assets do projeto")
    ap.add_argument("--somente-aquisicao", action="store_true",
                    help="Obtém e valida P1/P2 do GEE sem executar as análises")
    ap.add_argument("--p1", type=Path, help="GeoJSON P1 para modo local")
    ap.add_argument("--p2", type=Path, help="GeoJSON P2 para modo local")
    ap.add_argument("--saida", type=Path, help="Diretório da execução")
    ap.add_argument("--baixar-exemplo", action="store_true",
                    help="Baixa o caso de referência 24340828 sem usar GEE")
    ap.add_argument("--refazer", action="store_true",
                    help="Refaz etapas científicas, mesmo que já concluídas")
    ap.add_argument("--preparar-metodologia-v2", action="store_true",
                    help="Gerar P1 conectado/P2 retrospectivo em pasta versionada, "
                         "sem GEE e sem executar etapas dependentes ainda legadas")
    ap.add_argument("--patches", action="store_true", help="Exportar P1 conectado e P2 retrospectivo em ZIP")
    args = ap.parse_args(argv)
    raiz = (args.saida or ROOT / "execucoes" / str(args.id)).resolve()

    try:
        if args.id <= 0:
            raise ErroPipeline("ID GlobFire deve ser positivo.")
        if args.patches and (args.preparar_metodologia_v2 or args.somente_aquisicao or args.baixar_exemplo):
            raise ErroPipeline("Use --patches separadamente das outras opções de exportação.")
        if args.patches and args.p1 and args.origem in ("auto","local") and not args.p2:
            from burngeoflow.processamento.patches import exportar
            exportar(args.p1, raiz, args.id)
            return 0
        if args.preparar_metodologia_v2:
            if args.origem not in ("auto", "local") or args.baixar_exemplo or args.somente_aquisicao:
                raise ErroPipeline(
                    "--preparar-metodologia-v2 utiliza apenas P1 local, "
                    "sem aquisição GEE nem download de exemplo."
                )
            if args.p2 is not None:
                raise ErroPipeline(
                    "Modo v2 usa somente P1 original. Não informe --p2."
                )
            fontes = [
                args.p1,
                raiz / "dados" / f"estudo_caso_{args.id}" /
                    f"P1_componentes_{args.id}.geojson",
                ROOT / "dados" / f"estudo_caso_{args.id}" /
                    f"P1_componentes_{args.id}.geojson",
            ]
            fonte = next((p for p in fontes if p is not None and p.is_file()), None)
            if fonte is None:
                raise ErroPipeline(
                    f"ID {args.id}: P1 original não localizado localmente. "
                    "Nenhuma aquisição GEE foi iniciada."
                )
            from burngeoflow.processamento.metodologia_v2 import reconstruir
            destino = raiz / "dados" / f"estudo_caso_{args.id}" / "derivados_v2"
            print(f"[V2] Reconstruindo P1/P2 a partir de {fonte}", flush=True)
            print(json.dumps(reconstruir(fonte, destino, id_esperado=args.id),
                             ensure_ascii=False, indent=2), flush=True)
            return 0
        if (args.p1 is None) != (args.p2 is None):
            raise ErroPipeline("--p1 e --p2 devem ser informados juntos.")
        if args.baixar_exemplo and args.origem in {"gee", "brutos"}:
            raise ErroPipeline("--baixar-exemplo não pode ser combinado com --origem gee.")
        if args.origem in {"gee", "brutos"} and args.p1 is not None:
            raise ErroPipeline("--p1 e --p2 são opções do modo local.")
        if args.somente_aquisicao and args.origem == "local":
            raise ErroPipeline("--somente-aquisicao exige --origem gee ou auto sem cache.")

        cache_execucao = raiz / "dados" / f"estudo_caso_{args.id}"
        cache_referencia = ROOT / "dados" / f"estudo_caso_{args.id}"
        def par_cache(pasta: Path) -> tuple[Path, Path] | None:
            a = pasta / f"P1_componentes_{args.id}.geojson"
            b = pasta / f"P2_regiao_movel_{args.id}.geojson"
            return (a, b) if a.is_file() and b.is_file() else None

        # Produtos auxiliares GEE não sobrescrevem os GeoJSONs lidos pelo Atlas.
        pasta_patches = raiz / "patches" / "aquisicao_p1"
        pasta_patches_legada = raiz / "patches" / "aquisicao"
        if args.patches and args.origem in ("auto","local") and not args.p1:
            for base in (pasta_patches, pasta_patches_legada, cache_execucao, cache_referencia):
                fonte = base / f"P1_componentes_{args.id}.geojson"
                if fonte.is_file():
                    from burngeoflow.processamento.patches import exportar
                    exportar(fonte, raiz, args.id)
                    return 0
        entrada_p1, entrada_p2 = args.p1, args.p2
        dados_locais = bool(args.baixar_exemplo or args.p1)
        if not dados_locais:
            candidatos = par_cache(cache_execucao) or par_cache(cache_referencia)
            if candidatos:
                entrada_p1, entrada_p2 = candidatos
                dados_locais = True

        modo = args.origem
        if modo == "auto":
            modo = "local" if dados_locais and not args.somente_aquisicao else "gee"
        if modo == "local":
            if args.somente_aquisicao:
                raise ErroPipeline("--somente-aquisicao exige aquisição GEE.")
            if args.patches:
                from burngeoflow.processamento.patches import exportar
                if entrada_p1 is None:
                    raise ErroPipeline("P1 ausente. Escolha Automática para baixar pelo GEE.")
                exportar(entrada_p1, raiz, args.id)
                return 0
            executar(
                args.id, saida=raiz, p1=entrada_p1, p2=entrada_p2,
                baixar_exemplo=args.baixar_exemplo, refazer=args.refazer,
            )
            return 0

        if args.patches:
            print("[PATCHES] Aquisição exclusivamente de P1 acumulado. "
                  "P2 será reconstruído localmente a partir do maior patch final.", flush=True)
        from burngeoflow.aquisicao.earth_engine import adquirir, reprocessar_brutos
        if modo == "brutos":
            if args.patches:
                bruto = pasta_patches / "brutos_gee"
                nome_p1 = f"P1_componentes_{args.id}.geojson"
                if not (bruto / nome_p1).is_file():
                    for base in (pasta_patches_legada, cache_execucao):
                        fonte = base / "brutos_gee"
                        if (fonte / nome_p1).is_file():
                            bruto.mkdir(parents=True, exist_ok=True)
                            for nome in (nome_p1, "diagnostico_geometrias.json",
                                         "diagnostico_geometrias_p1.json"):
                                if (fonte / nome).is_file():
                                    shutil.copy2(fonte / nome, bruto / nome)
                            break
            p1, p2, metadata = reprocessar_brutos(
                args.id, pasta_patches if args.patches else cache_execucao,
                somente_p1=args.patches,
            )
        else:
            p1, p2, metadata = adquirir(
                args.id,
                pasta_patches if args.patches else cache_execucao,
                ano=args.ano,
                projeto=args.projeto,
                autenticar=args.autenticar,
                pagina=args.pagina_gee,
                modo_gee=args.modo_gee,
                somente_p1=args.patches,
            )
        if args.patches:
            from burngeoflow.processamento.patches import exportar
            exportar(p1, raiz, args.id)
            return 0
        if args.somente_aquisicao:
            print(json.dumps(metadata, indent=2, ensure_ascii=False))
            return 0
        executar(
            args.id, saida=raiz, p1=p1, p2=p2,
            refazer=args.refazer, origem=("GeoJSON bruto GEE revalidado" if modo == "brutos"
                                        else "Google Earth Engine / GlobFire v2"),
        )
    except KeyboardInterrupt:
        print("\n[GEE] Execução interrompida pelo usuário (Ctrl+C).", file=sys.stderr)
        return 130
    except (ErroPipeline, OSError, ValueError) as exc:
        print(f"[ERRO] {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        # Também captura falhas de autenticação, API e exportação do GEE.
        # Mantém os detalhes nos rastros de exceção no código para depuração.
        print(f"[ERRO] {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
