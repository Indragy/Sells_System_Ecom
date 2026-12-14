"""Rotas da fila de análises (item 6): upload direto ao Storage + trabalhador."""

from __future__ import annotations

import hmac
import os
import uuid

from fastapi import APIRouter, BackgroundTasks, Body, Header, HTTPException

import fila_analises
from registro import registrar
from rotas.comum import _usuario_assinante

router = APIRouter()


def _job_valido(job_id: str) -> str:
    try:
        return str(uuid.UUID(job_id))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Análise não encontrada.") from exc


def _chamar(funcao, *args):
    try:
        return funcao(*args)
    except fila_analises.PedidoInvalido as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except fila_analises.FilaIndisponivel as exc:
        registrar("erro", "fila_indisponivel", excecao=exc)
        raise HTTPException(status_code=503, detail="O envio de planilhas grandes não está disponível agora.") from exc


@router.post("/api/analises/jobs")
def criar_job(corpo: dict = Body(default={}), authorization: str | None = Header(default=None)) -> dict:
    usuario = _usuario_assinante(authorization)
    nomes = corpo.get("arquivos")
    if not isinstance(nomes, list) or not all(isinstance(n, str) for n in nomes):
        raise HTTPException(status_code=400, detail="Informe a lista de nomes dos arquivos.")
    return _chamar(fila_analises.criar_job, usuario.tenant_id, nomes)


@router.post("/api/analises/jobs/{job_id}/iniciar")
def iniciar_job(job_id: str, tarefas: BackgroundTasks, authorization: str | None = Header(default=None)) -> dict:
    usuario = _usuario_assinante(authorization)
    _chamar(fila_analises.iniciar_job, usuario.tenant_id, _job_valido(job_id))
    # Processa logo depois de responder (mesma função, até o prazo); o
    # agendador da rota interna pega o que sobrar.
    tarefas.add_task(fila_analises.rodar_trabalhador)
    return {"job_id": job_id, "status": "pendente"}


@router.get("/api/analises/jobs/{job_id}")
def status_job(job_id: str, authorization: str | None = Header(default=None)) -> dict:
    usuario = _usuario_assinante(authorization)
    return _chamar(fila_analises.status_job, usuario.tenant_id, _job_valido(job_id))


@router.get("/api/interno/trabalhador-analises")
def trabalhador(authorization: str | None = Header(default=None)) -> dict:
    segredo = os.environ.get("CRON_SECRET") or ""
    recebido = (authorization or "").removeprefix("Bearer ").strip()
    if len(segredo) < 32 or not hmac.compare_digest(recebido.encode(), segredo.encode()):
        raise HTTPException(status_code=401, detail="Não autorizado.")
    return _chamar(fila_analises.rodar_trabalhador)
