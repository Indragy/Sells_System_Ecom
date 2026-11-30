"""Ferramentas que os Modos do Alfred dão à IA no chat: a definição (o que
a IA vê) e a execução (Python). A IA escolhe a ferramenta e os dados de
entrada; o resultado é sempre calculado aqui."""

from __future__ import annotations

import json
from collections.abc import Callable

import cotacao
import parametros_financeiros

_FORNECEDORES_SCHEMA = {
    "type": "array",
    "description": "Fornecedores cotados.",
    "items": {
        "type": "object",
        "properties": {
            "nome": {"type": "string"},
            "faixas": {
                "type": "array",
                "description": "Preço por faixa de quantidade (a partir de quantidade_minima).",
                "items": {
                    "type": "object",
                    "properties": {
                        "quantidade_minima": {"type": "number"},
                        "preco_unitario": {"type": "number"},
                    },
                    "required": ["preco_unitario"],
                },
            },
            "moq": {"type": "number", "description": "Pedido mínimo em unidades."},
            "frete_total": {"type": "number", "description": "Frete de entrada do pedido, em R$."},
            "impostos_percentual": {"type": "number", "description": "Impostos de entrada, % sobre a mercadoria."},
            "outras_taxas_total": {"type": "number", "description": "Outras taxas do pedido, em R$."},
            "prazo_entrega_dias": {"type": "number"},
            "prazo_pagamento_dias": {"type": "number"},
        },
        "required": ["nome", "faixas"],
    },
}

DEFINICOES: dict[str, dict] = {
    "calcular_cotacao": {
        "name": "calcular_cotacao",
        "description": (
            "Calculadora de cotação: compara fornecedores pelo custo desembarcado por unidade (preço da faixa + "
            "frete + impostos + taxas, rateados), respeita MOQ e a cobertura máxima de estoque, escolhe a "
            "quantidade ótima e o fornecedor mais barato, mostra a economia em R$ e % e alerta capital parado. "
            "Chame sempre que o usuário trouxer cotações, preços por faixa ou pedir o fornecedor mais barato. "
            "Use apenas números que o usuário informou; não invente preço, frete ou imposto."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "fornecedores": _FORNECEDORES_SCHEMA,
                "sku": {"type": "string", "description": "SKU da análise atual, para usar demanda e estoque dela."},
                "demanda_diaria": {"type": "number", "description": "Venda média diária, se o usuário informou."},
                "estoque_atual": {"type": "number"},
                "quantidade_desejada": {"type": "number", "description": "Só se o usuário fixou a quantidade."},
            },
            "required": ["fornecedores"],
        },
    },
}


def sku_do_payload(payload: dict | None, sku: str | None) -> dict | None:
    if not payload or not sku:
        return None
    alvo = str(sku).strip().lower()
    return next((s for s in payload.get("skus") or [] if str(s.get("sku", "")).lower() == alvo), None)


def _executar_cotacao(entrada: dict, payload: dict | None, parametros: dict) -> dict:
    demanda = entrada.get("demanda_diaria")
    estoque = entrada.get("estoque_atual")
    fonte = "cotação informada pelo usuário no chat"
    linha = sku_do_payload(payload, entrada.get("sku"))
    if linha is not None:
        demanda = demanda if demanda is not None else linha.get("previsao_demanda_diaria")
        estoque = estoque if estoque is not None else linha.get("posicao_estoque", linha.get("estoque_atual"))
        fonte += f"; demanda e estoque do SKU {linha.get('sku')} na análise das planilhas"
    return cotacao.calcular_cotacao(
        entrada.get("fornecedores") or [],
        demanda_diaria=demanda,
        estoque_atual=estoque or 0,
        cobertura_maxima_dias=(parametros.get("limites") or {}).get("cobertura_maxima_dias"),
        quantidade_desejada=entrada.get("quantidade_desejada"),
        fonte=fonte,
    )


EXECUTORES: dict[str, Callable[[dict, dict | None, dict], dict]] = {
    "calcular_cotacao": _executar_cotacao,
}
ERROS_DE_ENTRADA = (cotacao.CotacaoInvalida, ValueError)


def definicoes_permitidas(nomes: tuple[str, ...]) -> list[dict]:
    return [DEFINICOES[n] for n in nomes if n in DEFINICOES]


def executar(nome: str, entrada: dict, payload: dict | None, empresa: str | None) -> str | None:
    """Texto (JSON) do resultado para a IA, ou None se a ferramenta não é de modo."""
    executor = EXECUTORES.get(nome)
    if executor is None:
        return None
    parametros = parametros_financeiros.carregar(empresa or "local")
    try:
        return json.dumps(executor(entrada or {}, payload, parametros), ensure_ascii=False)
    except ERROS_DE_ENTRADA as exc:
        return f"Não consegui calcular: {exc} Peça ao usuário o dado que falta ou está errado."
