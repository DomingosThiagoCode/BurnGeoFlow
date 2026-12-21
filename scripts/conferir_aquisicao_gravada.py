"""Reproduz a cadeia de aquisição a partir de páginas reais, sem rede nem escrita na origem."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from burngeoflow.aquisicao.earth_engine import (
    ASSET,
    ERRO_GEOMETRICO_M,
    obter_geojson,
    salvar_bruto,
    reprocessar_brutos,
)


def ler(path):
    return json.loads(path.read_text(encoding="utf8"))


def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def hash_json_linha(path):
    """Normaliza somente a quebra de linha terminal escrita por Python no Windows."""
    h = sha256()
    tail = b""
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024**2), b""):
            data = tail + chunk
            h.update(data[:-2])
            tail = data[-2:]
    h.update(b"\n" if tail == b"\r\n" else tail)
    return h.hexdigest()


def conferir(pasta, evento):
    meta = ler(pasta / f"aquisicao_{evento}.json")
    brutos = pasta / "brutos_gee"
    nome = f"P1_componentes_{evento}.geojson"
    diag = ler(brutos / "diagnostico_geometrias_p1.json")
    chave = (
        f"{ASSET}/{meta['ano_dataset']}:id={evento}:alg=acumulado_p1_v1:"
        f"max_erro={ERRO_GEOMETRICO_M}:pagina={meta['pagina']}"
    )
    if (
        meta["id_incendio"] != evento
        or meta["assinatura_aquisicao"] != chave
        or diag["status"] != "validado"
        or meta["colecao"] != f"{ASSET}/{meta['ano_dataset']}"
    ):
        raise ValueError("Origem, método ou diagnóstico incompatível")
    lote = meta["estrategia_gee"] == "lote"
    if lote:
        estado = ler(brutos / f"estado_batch_p1_{evento}.json")
        tarefa = estado["tarefas"]["P1"]
        if (
            estado["assinatura"] != chave + ":batch_v1"
            or not estado["finalizado"]
            or tarefa["estado"] != "COMPLETED"
            or tarefa["asset"] not in meta["assets_batch_temporarios"]
        ):
            raise ValueError("Lote incompatível ou incompleto")
        paginas = brutos / "paginas_batch" / tarefa["asset"].rsplit("/", 1)[-1]
        chave += ":batch:P1:" + tarefa["asset"]
    else:
        paginas = brutos / "paginas_P1_apenas"
        chave += ":P1"
    for path, k in [
        (brutos / nome, "geojsons_brutos"),
        (pasta / nome, "geojsons_publicados"),
    ]:
        if digest(path) != diag[k]["P1"]["sha256"]:
            raise ValueError(f"SHA divergente em {k}")
    arquivos = sorted(paginas.glob("pagina_*.json"))
    if not arquivos or [p.name for p in arquivos] != [
        f"pagina_{i + 1:05d}.json" for i in range(len(arquivos))
    ]:
        raise ValueError("Páginas ausentes ou fora da sequência")
    for i, path in enumerate(arquivos):
        resposta = ler(path)["resposta"]
        if bool(resposta.get("next_page_token") or resposta.get("nextPageToken")) != (
            i < len(arquivos) - 1
        ):
            raise ValueError(f"Encadeamento incompleto na página {i + 1}")
    # Sem instância ee, uma página ausente nunca provoca requisição remota.
    fc = obter_geojson(
        None,
        None,
        pagina=meta["pagina"],
        pasta_paginas=paginas,
        chave_cache=chave,
        informar=lambda _: None,
    )
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        salvo = salvar_bruto(base, evento, "P1", fc)
        del fc
        if hash_json_linha(salvo) != hash_json_linha(brutos / nome):
            raise ValueError("Páginas não reproduzem o bruto arquivado")
        p1, _, novo = reprocessar_brutos(
            evento, base, somente_p1=True, informar=lambda _: None
        )
        if (
            hash_json_linha(p1) != hash_json_linha(pasta / nome)
            or novo["datas"] != meta["datas"]
            or novo["componentes_p1"] != meta["componentes_p1"]
        ):
            raise ValueError("P1 reprocessado diverge da aquisição")
        return dict(
            id_incendio=evento,
            paginas=len(arquivos),
            lote=lote,
            datas=novo["datas"],
            componentes_p1=novo["componentes_p1"],
            modificacoes=novo["modificacoes"],
            sha256_bruto=digest(salvo),
            sha256_p1=digest(p1),
            sha256_bruto_original=digest(brutos / nome),
            sha256_p1_original=digest(pasta / nome),
            equivalente_apos_normalizar_fim_de_linha=True,
            nova_consulta_gee=False,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("execucoes", type=Path)
    parser.add_argument("eventos", type=int, nargs="+")
    args = parser.parse_args()
    for evento in args.eventos:
        print(
            json.dumps(
                conferir(
                    args.execucoes / str(evento) / "patches" / "aquisicao_p1", evento
                )
            ),
            flush=True,
        )
