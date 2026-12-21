"""Retoma uma confirmação E5 interrompida após salvar P1, fora da pasta sincronizada."""
from argparse import ArgumentParser
from contextlib import closing
import os
from pathlib import Path
from shutil import copyfile, copytree
import sqlite3
from tempfile import TemporaryDirectory

from scripts import confirmar_e5 as e5
from scripts.conferir_aquisicao_gravada import conferir as conferir_aquisicao


RELATORIO = Path("confirmacao_e5/confirmacao.json")
MANIFESTO = RELATORIO.with_name("manifesto.json")


def destino_padrao():
    raiz = os.environ.get("LOCALAPPDATA")
    if not raiz:
        raise ValueError("Informe --base apontando para uma pasta local nova")
    return Path(raiz) / "BurnGeoFlow" / "E5"


def copiar_evento(origem, destino, eid, publicacao=None):
    rel = Path(str(eid)) / "patches"
    fonte, alvo = origem / rel, destino / rel
    # A aquisição contém as páginas, os brutos, o diagnóstico e o P1 validado.
    # Não transportar checkpoints bloqueados nem um ZIP sem indicadores.
    copytree(fonte / "aquisicao_p1", alvo / "aquisicao_p1", copy_function=copyfile)
    if publicacao is not None:
        copytree(fonte / publicacao, alvo / publicacao, copy_function=copyfile)
    else:
        conferir_aquisicao(alvo / "aquisicao_p1", eid)


def preparar(origem, base, lote):
    """Publica uma cópia verificada apenas uma vez. Nunca faz consultas remotas."""
    origem, base = origem.resolve(), base.resolve()
    if origem == base or origem in base.parents or base in origem.parents:
        raise ValueError("Escolha uma base local separada da pasta original")
    if base.exists():
        raise FileExistsError("Destino existente. A cópia local não será sobrescrita")
    controle = origem / "homologacao_piloto/controle.sqlite3"
    if not controle.is_file():
        raise FileNotFoundError("Controle da execução original ausente")
    with closing(sqlite3.connect(controle, timeout=0)) as db:
        db.execute("BEGIN IMMEDIATE")
        cache = origem / "catalogo_globfire" / e5.CACHE
        candidatos = e5.amostra(cache if cache.is_file() else None)
        d = e5.conferir(origem / RELATORIO, candidatos, origem)
        erro = d.get("interrupcao", {})
        n = len(d["resultados"])
        if (n >= len(candidatos) or candidatos[n]["rodada"] != lote
                or erro.get("lote") != lote or erro.get("id") != candidatos[n]["id"]
                or erro.get("etapa") != "aquisicao_processamento_auditoria"
                or erro.get("tipo") not in ("RuntimeError", "PermissionError")):
            raise ValueError("Não há interrupção de processamento compatível neste lote")
        eid = candidatos[n]["id"]
        pasta = origem / str(eid) / "patches"
        if any(pasta.glob("*/indicadores-retro-3/indicadores.json")):
            raise ValueError("Já existem indicadores para o caso interrompido. Revise a publicação")
        if any((origem / str(c["id"]) / "patches").exists() for c in candidatos[n+1:]):
            raise ValueError("Há dados dos casos seguintes. Verifique a origem antes de prosseguir")
        base.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=base.parent) as tmp:
            copia = Path(tmp) / "E5"
            (copia / RELATORIO.parent).mkdir(parents=True)
            for rel in (RELATORIO, MANIFESTO):
                copyfile(origem / rel, copia / rel)
            for item in d["resultados"]:
                copiar_evento(origem, copia, item["id"], item["publicacao"])
            copiar_evento(origem, copia, eid)
            if e5.conferir(copia / RELATORIO, candidatos, copia) != d:
                raise ValueError("Cópia local divergente")
            if base.exists():
                raise FileExistsError("Outra cópia local já existe")
            copia.rename(base)
    print("Cópia verificada.", n, "conferidos. P1 local disponível para", eid, flush=True)


def executar(origem, base, lote, consultar=False, retomar=False):
    if lote not in (1, 2, 3, 4):
        raise ValueError("Lote inválido")
    if not base.exists():
        if not retomar:
            raise ValueError("A primeira cópia requer --retomar após revisar a interrupção")
        preparar(origem, base, lote)
    if not (base / RELATORIO).is_file() or base.resolve() == origem.resolve():
        raise ValueError("Base local inválida. Preserve os arquivos existentes")
    if (origem / MANIFESTO).read_bytes() != (base / MANIFESTO).read_bytes():
        raise ValueError("O manifesto local não corresponde ao original")
    original = e5.ler(origem / RELATORIO)
    atual = e5.ler(base / RELATORIO)
    if original["resultados"] != atual["resultados"][:len(original["resultados"])]:
        raise ValueError("A origem avançou separadamente. Confira as duas cópias")
    return e5.executar(base, None, lote=lote, consultar=consultar, retomar=retomar)


def main():
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("--lote", type=int, choices=range(1, 5), required=True)
    ap.add_argument("--base", type=Path, help="Destino local. Padrão no Windows em LOCALAPPDATA/BurnGeoFlow/E5")
    ap.add_argument("--consultar", action="store_true", help="Permitir GEE para os casos sem aquisição no lote")
    ap.add_argument("--retomar", action="store_true", help="Após revisar a falha, iniciar cópia ou retomar o lote")
    args = ap.parse_args()
    try:
        base = args.base or destino_padrao()
        print("Base local", base, flush=True)
        d = executar(e5.piloto.RAIZ / "execucoes", base, args.lote, args.consultar, args.retomar)
        print("Conferidos", len(d["resultados"]), "de 16. Lotes completos", d["resumo"]["lotes_concluidos"])
        print("Relatório", base / RELATORIO)
    except (OSError, ValueError, RuntimeError, KeyError, sqlite3.Error) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    main()
