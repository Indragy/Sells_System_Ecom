"""Modos do Alfred: lista de modos, parâmetros financeiros por canal e as
ferramentas de cada modo (calculadora de cotação, ranking e projeção,
análise de mercado e rascunhos). Toda conta é Python (nucleo_financeiro);
nada aqui compra, pede ou publica — só calcula e sugere."""

from __future__ import annotations

from fastapi import APIRouter, Body, Header, HTTPException

import cotacao
import modos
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


@router.get("/api/modos")
def modos_listar() -> dict:
    return {"padrao": modos.MODO_PADRAO, "modos": [m.como_dict() for m in modos.listar()]}


@router.post("/api/cotacao")
def cotacao_calcular(corpo: dict = Body(default={}), authorization: str | None = Header(default=None)) -> dict:
    """Calculadora de cotação (tela própria). A cobertura máxima vem dos
    parâmetros da empresa, a menos que o corpo traga outra."""
    usuario = _usuario_assinante(authorization)
    limites = parametros_financeiros.carregar(usuario.tenant_id)["limites"]
    try:
        return cotacao.calcular_cotacao(
            corpo.get("fornecedores") or [],
            demanda_diaria=corpo.get("demanda_diaria"),
            estoque_atual=corpo.get("estoque_atual") or 0,
            cobertura_maxima_dias=corpo.get("cobertura_maxima_dias", limites.get("cobertura_maxima_dias")),
            quantidade_desejada=corpo.get("quantidade_desejada"),
            fonte=str(corpo.get("fonte") or "cotação informada na calculadora")[:200],
        )
    except (cotacao.CotacaoInvalida, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/api/cotacao/importar")
def cotacao_importar(corpo: dict = Body(default={}), authorization: str | None = Header(default=None)) -> dict:
    _usuario_assinante(authorization)
    fornecedores, erros = cotacao.importar_cotacoes(str(corpo.get("texto") or ""))
    return {"fornecedores": fornecedores, "erros": erros}
