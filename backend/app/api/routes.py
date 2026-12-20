"""API REST somente leitura do BurnGeoFlow, desacoplada da computação GEE."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from typing import Literal
import logging

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import FileResponse, StreamingResponse, JSONResponse

from backend.app.core.errors import EventoNaoEncontrado
from backend.app.repositories.eventos import RepositorioEventos
from backend.app.repositories.geojson_index import IndiceGeoJSON
from backend.app.schemas.events import DataEvento, EventoListado, VisaoEvento

logger = logging.getLogger("burngeoflow.api")
router = APIRouter(prefix="/api", tags=["eventos"])


def repo(request: Request) -> RepositorioEventos:
    return request.app.state.repositorio


@router.get("/health")
def health():
    return {"status": "ok", "service": "burngeoflow-api",
            "jobs_enabled": True, "scientific_data_read_only": True}


@router.get("/events", response_model=list[EventoListado])
def eventos(r: RepositorioEventos = Depends(repo)):
    return [{"id_incendio": n} for n in r.listar()]


@router.get("/events/{incendio}/estado-local")
def estado_local(incendio: int, r: RepositorioEventos = Depends(repo)):
    """Indicação leve de publicação existente, sem recalcular."""
    return r.estado_local(incendio)


@router.get("/events/{incendio}/pipeline-status")
def progresso_pipeline(incendio: int, r: RepositorioEventos = Depends(repo)):
    """Diagnóstico da publicação atual, ou dos checkpoints históricos se ausente.

    Não exige P1/P2 completos, não consulta o GEE e não altera arquivos.
    """
    from backend.app.services.estado_pipeline import inspecionar_pipeline
    from backend.app.core.errors import EntradaInvalida
    if incendio <= 0:
        raise EntradaInvalida("ID deve ser positivo.")
    return inspecionar_pipeline(incendio, r.base)


@router.get("/events/{incendio}/overview", response_model=VisaoEvento)
def resumo(incendio: int, r: RepositorioEventos = Depends(repo)):
    return r.resumo(incendio)


@router.get("/events/{incendio}/preliminares")
def preliminares(incendio: int, r: RepositorioEventos = Depends(repo)):
    return r.preliminares(incendio)


@router.get("/events/{incendio}/series")
def serie(incendio: int, r: RepositorioEventos = Depends(repo)):
    return r.series(incendio)


@router.get("/events/{incendio}/analysis")
def analise_regiao(incendio: int, r: RepositorioEventos = Depends(repo)):
    """Trajetórias e forma da Etapa 4, sem reprocessar os dados."""
    return r.analise_regiao(incendio)


@router.get("/events/{incendio}/transitions")
def transicoes(incendio: int, r: RepositorioEventos = Depends(repo)):
    return r.transicoes(incendio)


@router.get("/events/{incendio}/dates/{dia}", response_model=DataEvento)
def dados_data(incendio: int, dia: str, r: RepositorioEventos = Depends(repo)):
    return r.dia(incendio, dia)


@router.get("/events/{incendio}/dates/{dia}/geometry")
def geometria(
    incendio: int,
    dia: str,
    layer: Literal["p1", "p2"] = Query(default="p1"),
    r: RepositorioEventos = Depends(repo),
):
    pasta, manifesto = r.camada(incendio, dia, layer)
    etag = '"' + sha256(
        f"{manifesto['sha256']}:{layer}:{dia}".encode("ascii")
    ).hexdigest() + '"'
    if pasta is None:
        return JSONResponse({"type": "FeatureCollection", "features": []}, media_type="application/geo+json",
                            headers={"ETag": etag, "Cache-Control": "private, no-cache"})
    return StreamingResponse(
        IndiceGeoJSON.iterar_geojson(pasta, dia),
        media_type="application/geo+json",
        headers={"ETag": etag, "Cache-Control": "private, no-cache"},
    )


@router.get("/events/{incendio}/downloads/series.csv")
def baixar_serie(incendio: int, r: RepositorioEventos = Depends(repo)):
    # Verifica proveniência, ID e disponibilidade antes de devolver o arquivo.
    linhas = r.series(incendio)
    if not linhas:
        raise EventoNaoEncontrado("Série temporal ainda indisponível")
    arquivos = r.arquivos(incendio)
    caminho = arquivos["serie"]
    if "manifesto_patches" in arquivos:
        from burngeoflow.analises.indicadores_patches import VERSAO
        atual = arquivos["raiz"] / VERSAO / "serie.csv"
        if atual.is_file() and "p2_indice_forma" in linhas[0]:
            caminho = atual
    return FileResponse(
        caminho, media_type="text/csv",
        filename=f"BurnGeoFlow_{incendio}_serie.csv",
    )
