"""Modos do Alfred: lista de modos, parâmetros financeiros por canal e as
ferramentas de cada modo (calculadora de cotação, ranking e projeção,
análise de mercado e rascunhos). Toda conta é Python (nucleo_financeiro);
nada aqui compra, pede ou publica — só calcula e sugere."""

from __future__ import annotations

from fastapi import APIRouter, Body, Header, HTTPException

import cotacao
import ferramentas_modos
import lucro_maximo
import modos
import parametros_financeiros
from contexto_assinado import conferir
from mercado import conteudo, pipeline
from mercado.conectores import conectores_padrao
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
    parametros = parametros_financeiros.carregar(usuario.tenant_id)
    limites = parametros["limites"]
    try:
        return cotacao.calcular_cotacao(
            corpo.get("fornecedores") or [],
            demanda_diaria=corpo.get("demanda_diaria"),
            estoque_atual=corpo.get("estoque_atual") or 0,
            cobertura_maxima_dias=corpo.get("cobertura_maxima_dias", limites.get("cobertura_maxima_dias")),
            quantidade_desejada=corpo.get("quantidade_desejada"),
            custo_capital_mensal_percentual=parametros["caixa"].get("custo_capital_mensal_percentual"),
            fonte=str(corpo.get("fonte") or "cotação informada na calculadora")[:200],
        )
    except (cotacao.CotacaoInvalida, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/api/cotacao/fornecedores")
def cotacao_fornecedores_ler(authorization: str | None = Header(default=None)) -> dict:
    usuario = _usuario_assinante(authorization)
    return {"fornecedores": cotacao.ler_fornecedores_salvos(usuario.tenant_id)}


@router.put("/api/cotacao/fornecedores")
def cotacao_fornecedores_salvar(
    corpo: dict = Body(default={}), authorization: str | None = Header(default=None)
) -> dict:
    """Guarda os fornecedores da tela; o chat passa a usar os mesmos."""
    usuario = _usuario_assinante(authorization)
    try:
        return {"fornecedores": cotacao.salvar_fornecedores(usuario.tenant_id, corpo.get("fornecedores"))}
    except cotacao.CotacaoInvalida as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/api/cotacao/importar")
def cotacao_importar(corpo: dict = Body(default={}), authorization: str | None = Header(default=None)) -> dict:
    _usuario_assinante(authorization)
    fornecedores, erros = cotacao.importar_cotacoes(str(corpo.get("texto") or ""))
    return {"fornecedores": fornecedores, "erros": erros}


@router.post("/api/lucro/ranking")
def lucro_ranking(corpo: dict = Body(default={}), authorization: str | None = Header(default=None)) -> dict:
    """Ranking e projeção do modo Lucro Máximo. Produtos vêm do corpo
    (`produtos`) e/ou da análise atual (`analysis_context`, só se a
    assinatura do servidor conferir)."""
    usuario = _usuario_assinante(authorization)
    parametros = parametros_financeiros.carregar(usuario.tenant_id)
    canal = str(corpo.get("canal") or "")
    produtos = [p for p in (corpo.get("produtos") or []) if isinstance(p, dict)][:200]
    produtos = [{**p, "canal": p.get("canal") or canal} for p in produtos]
    contexto = conferir(corpo.get("analysis_context"), usuario.tenant_id)
    if contexto is not None:
        produtos += ferramentas_modos.produtos_da_analise(contexto, canal, corpo.get("skus"))
    if not produtos:
        raise HTTPException(
            status_code=422,
            detail="Nenhum produto para avaliar: analise as planilhas no chat ou informe os produtos.",
        )
    return lucro_maximo.avaliar_e_ranquear(produtos, parametros)


@router.get("/api/mercado/fontes")
def mercado_fontes(authorization: str | None = Header(default=None)) -> dict:
    _usuario_assinante(authorization)
    return {"fontes": [c.status() for c in conectores_padrao()]}


@router.post("/api/mercado/analise")
def mercado_analise(corpo: dict = Body(default={}), authorization: str | None = Header(default=None)) -> dict:
    usuario = _usuario_assinante(authorization)
    itens = [i for i in (corpo.get("itens") or []) if isinstance(i, dict)]
    try:
        return pipeline.analisar_mercado(itens, parametros_financeiros.carregar(usuario.tenant_id))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/api/rascunhos")
def rascunhos_listar(authorization: str | None = Header(default=None)) -> dict:
    usuario = _usuario_assinante(authorization)
    return {"rascunhos": conteudo.listar(usuario.tenant_id)}


@router.post("/api/rascunhos")
def rascunhos_gerar(corpo: dict = Body(default={}), authorization: str | None = Header(default=None)) -> dict:
    """Gera os rascunhos-modelo de um produto e salva. Nada é publicado."""
    usuario = _usuario_assinante(authorization)
    produto = str(corpo.get("produto") or "")
    try:
        rascunhos = conteudo.gerar_rascunhos(produto, corpo.get("publico"), corpo.get("diferencial"))
        return {"rascunhos": conteudo.salvar(usuario.tenant_id, rascunhos, produto=produto, origem="modelo do Alfred")}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.delete("/api/rascunhos/{rascunho_id}")
def rascunhos_apagar(rascunho_id: str, authorization: str | None = Header(default=None)) -> dict:
    usuario = _usuario_assinante(authorization)
    if not conteudo.apagar(usuario.tenant_id, rascunho_id):
        raise HTTPException(status_code=404, detail="Rascunho não encontrado.")
    return {"apagado": True}
