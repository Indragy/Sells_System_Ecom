"""Modos do Alfred: lista de modos, parâmetros financeiros por canal e as
ferramentas de cada modo (calculadora de cotação, ranking e projeção,
análise de mercado e rascunhos). Toda conta é Python (nucleo_financeiro);
nada aqui compra, pede ou publica — só calcula e sugere."""

from __future__ import annotations

from fastapi import APIRouter, Body, Header, HTTPException

import parametros_financeiros
from rotas.comum import _usuario_assinante

router = APIRouter()


@router.get("/api/parametros")
def parametros_ler(authorization: str | None = Header(default=None)) -> dict:
    usuario = _usuario_assinante(authorization)
    return parametros_financeiros.carregar(usuario.tenant_id)


@router.put("/api/parametros")
def parametros_salvar(corpo: dict = Body(default={}), authorization: str | None = Header(default=None)) -> dict:
    usuario = _usuario_assinante(authorization)
    try:
        return parametros_financeiros.salvar(usuario.tenant_id, corpo)
    except parametros_financeiros.ParametrosInvalidos as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
