"""Operações locais: execução segura por ID, com estado persistido."""
from __future__ import annotations

import logging
from fastapi.responses import FileResponse

from fastapi import APIRouter, Depends, HTTPException, Request

from backend.app.core.config import origens_permitidas
from backend.app.repositories.jobs import JobConflito, JobNaoEncontrado
from backend.app.schemas.jobs import Execucao, LogsExecucao, NovaExecucao
from backend.app.services.job_service import JobService

logger = logging.getLogger("burngeoflow.jobs")
router = APIRouter(prefix="/api/jobs", tags=["execucoes"])


def servico(request: Request) -> JobService:
    if not hasattr(request.app.state, "job_service"):
        base = request.app.state.repositorio.base
        request.app.state.job_service = JobService(base)
    return request.app.state.job_service


def verificacao_mutacao(request: Request):
    # CORS não é autenticação. O serviço de jobs só aceita POST de
    # origem localhost previamente autorizada (ou cliente CLI sem Origin).
    host = request.url.hostname
    if host not in ("127.0.0.1", "localhost", "testserver"):
        raise HTTPException(status_code=403, detail="Somente host local")
    origin = request.headers.get("Origin")
    mesma_origem = str(request.base_url).rstrip("/")
    if origin and origin != mesma_origem and origin not in origens_permitidas():
        raise HTTPException(status_code=403, detail="Origin não permitida")


@router.get("", response_model=list[Execucao])
def listar(serv: JobService = Depends(servico)):
    return [dict(j, zip_disponivel=j["status"] in ("completed", "failed") and
                 _pacote(serv,j).is_file()) for j in serv.listar()]


def _pacote(serv, job):
    numero = str(job["incendio"])
    return serv.base / numero / "patches" / job["id"] / f"BurnGeoFlow_{numero}.zip"


@router.get("/{job_id}/patches.zip")
def baixar_patches(job_id: str, serv: JobService = Depends(servico)):
    job = status(job_id, serv)
    pacote = _pacote(serv, job)
    if job["status"] not in ("completed", "failed") or not pacote.is_file():
        raise HTTPException(status_code=404, detail="ZIP indisponível para esta tarefa")
    return FileResponse(pacote, media_type="application/zip", filename=pacote.name)


@router.post("", response_model=Execucao, status_code=202,
             dependencies=[Depends(verificacao_mutacao)])
def iniciar(req: NovaExecucao, serv: JobService = Depends(servico)):
    try:
        if not req.patches:
            raise HTTPException(status_code=400, detail="O painel exporta exclusivamente P1 conectado e P2 retrospectivo. Recarregue o frontend atualizado.")
        return serv.criar(req.id_incendio, req.origem, req.ano, patches=True)
    except JobConflito as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except RuntimeError as exc:
        logger.exception("Erro iniciando worker")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/{job_id}", response_model=Execucao)
def status(job_id: str, serv: JobService = Depends(servico)):
    try:
        return serv.obter(job_id)
    except (JobNaoEncontrado, ValueError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{job_id}/logs", response_model=LogsExecucao)
def logs(job_id: str, serv: JobService = Depends(servico)):
    try:
        return serv.log(job_id, limite=100)
    except (JobNaoEncontrado, ValueError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{job_id}/interromper", response_model=Execucao,
             dependencies=[Depends(verificacao_mutacao)])
def interromper(job_id: str, serv: JobService = Depends(servico)):
    try:
        return serv.interromper(job_id)
    except (JobNaoEncontrado, ValueError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except JobConflito as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
