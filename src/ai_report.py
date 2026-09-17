"""
Geração do relatório final em markdown a partir dos resultados de analysis.py.

Este módulo NUNCA faz contas. Ele monta um payload estruturado (JSON) com os
números já calculados por `analysis.py` e pede para um modelo da Anthropic
priorizar, justificar e redigir o relatório em linguagem natural. O prompt
deixa isso explícito para o modelo: os números já estão prontos, não devem
ser recalculados.

Modo mock: se a variável de ambiente ANTHROPIC_API_KEY não estiver definida,
`gerar_relatorio_markdown` gera um markdown básico diretamente a partir dos
dados (sem chamar nenhuma API), para permitir testar o pipeline de ponta a
ponta sem gastar créditos.
"""
from __future__ import annotations

import math
import os
from typing import Any

import pandas as pd

from analysis import ResultadoAnalise

MODELO_PADRAO = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5")
MAX_TOKENS_RESPOSTA = 4096

SECOES_OBRIGATORIAS = (
    "Resumo Executivo",
    "Lista Priorizada de Compras",
    "Alertas de Risco",
    "Itens sem Ação Necessária",
)


def _serializar(valor: Any) -> Any:
    """Converte tipos do pandas/numpy para tipos nativos serializáveis em JSON."""
    if valor is None:
        return None
    if isinstance(valor, (pd.Timestamp,)):
        return valor.date().isoformat()
    if isinstance(valor, float) and math.isnan(valor):
        return None
    if hasattr(valor, "item"):  # numpy scalars (int64, float64, bool_, etc.)
        return _serializar(valor.item())
    return valor


def montar_payload(resultado: ResultadoAnalise, hoje: pd.Timestamp) -> dict:
    """Monta o payload estruturado (JSON) com os resultados já calculados.
    Nenhum valor aqui é recomputado: é apenas a serialização do que
    `analysis.analisar_skus` já produziu.
    """
    skus = []
    for registro in resultado.resumo.to_dict(orient="records"):
        registro_serializado = {chave: _serializar(valor) for chave, valor in registro.items()}
        sku = registro_serializado["sku"]
        if sku in resultado.comparativo_fornecedores:
            registro_serializado["comparativo_fornecedores"] = [
                {chave: _serializar(valor) for chave, valor in linha.items()}
                for linha in resultado.comparativo_fornecedores[sku].to_dict(orient="records")
            ]
        skus.append(registro_serializado)

    return {
        "data_referencia": hoje.date().isoformat(),
        "total_skus_analisados": len(skus),
        "skus": skus,
    }


def _montar_prompt(payload: dict) -> str:
    import json

    payload_json = json.dumps(payload, ensure_ascii=False, indent=2)

    return f"""Você é um analista de compras sênior de um e-commerce que vende no
Mercado Livre e na Shopee, com estoque compartilhado entre os dois canais e
múltiplos fornecedores por SKU.

Os números abaixo já foram calculados por um pipeline determinístico em
Python (velocidade de venda, cobertura de estoque, data estimada de
ruptura, ponto de pedido, quantidade sugerida de compra já respeitando a
quantidade mínima de pedido de cada fornecedor, e margem estimada). NÃO
RECALCULE NADA: use os números exatamente como estão. Sua função é
priorizar, justificar e redigir o relatório em linguagem natural e clara
para um gestor de compras — não fazer nenhuma conta sozinho.

Este sistema NUNCA compra automaticamente. Ele apenas recomenda; a decisão
final é sempre humana. Deixe isso implícito no tom do relatório (sugestões,
não ordens).

Dados (JSON), um objeto por SKU já com todas as métricas calculadas:
{payload_json}

Gere o relatório em markdown com EXATAMENTE estas 4 seções, nesta ordem:

## Resumo Executivo
Um parágrafo curto ou poucos bullets com a visão geral: quantos SKUs
precisam de ação urgente, quantos estão com excesso de estoque, valor
total estimado de compra sugerida, e o(s) risco(s) mais crítico(s).

## Lista Priorizada de Compras
Uma tabela markdown com as colunas: SKU, Produto, Quantidade Sugerida,
Fornecedor Recomendado, Custo Estimado, Urgência, Justificativa. Inclua
apenas SKUs com quantidade sugerida maior que zero, ordenados por
urgência (mais crítico primeiro). A justificativa deve citar os números
relevantes (cobertura em dias, lead time, ponto de pedido) sem inventar
valores que não estejam nos dados.

## Alertas de Risco
Destaque os SKUs classificados como "Crítico" (risco de ruptura antes que
uma nova compra chegue) com a data estimada de ruptura e o motivo. Se
houver SKU com mais de um fornecedor, comente a diferença de margem entre
eles usando o campo `comparativo_fornecedores`.

## Itens sem Ação Necessária
Liste brevemente os SKUs classificados como "OK", "Excesso" ou "Sem Giro",
agrupando por classificação, sem necessidade de detalhar cada um.

Escreva em português do Brasil, tom profissional e direto. Não use nenhum
número que não esteja presente nos dados fornecidos."""


def _gerar_relatorio_via_anthropic(payload: dict, modelo: str) -> str:
    import anthropic

    cliente = anthropic.Anthropic()
    prompt = _montar_prompt(payload)

    resposta = cliente.messages.create(
        model=modelo,
        max_tokens=MAX_TOKENS_RESPOSTA,
        messages=[{"role": "user", "content": prompt}],
    )
    return "".join(bloco.text for bloco in resposta.content if bloco.type == "text").strip()


def _formatar_moeda(valor: float | None) -> str:
    if valor is None:
        return "N/D"
    return f"R$ {valor:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def _justificativa_mock(sku: dict) -> str:
    urgencia = sku["urgencia"]
    cobertura = sku.get("cobertura_dias")
    lead_time = sku.get("lead_time_dias")

    if urgencia == "Crítico":
        if sku.get("estoque_atual", 0) <= 0:
            return "Estoque zerado com demanda ativa; compra necessária imediatamente."
        return (
            f"Cobertura de {cobertura:.1f} dia(s), menor que o lead time do fornecedor "
            f"({lead_time} dias) — risco de ruptura antes da chegada de um novo pedido."
        )
    if urgencia == "Atenção":
        return (
            f"Estoque já atingiu o ponto de pedido (cobertura de {cobertura:.1f} dias); "
            f"ainda há tempo dentro do lead time de {lead_time} dias, mas é hora de comprar."
        )
    return "Sem urgência de compra no momento."


def _gerar_relatorio_mock(payload: dict) -> str:
    """Gera um markdown básico diretamente a partir dos dados, sem chamar
    nenhuma API. Usado quando ANTHROPIC_API_KEY não está definida."""
    skus = payload["skus"]
    criticos = [s for s in skus if s["urgencia"] == "Crítico"]
    atencao = [s for s in skus if s["urgencia"] == "Atenção"]
    excesso = [s for s in skus if s["urgencia"] == "Excesso"]
    sem_giro = [s for s in skus if s["urgencia"] == "Sem Giro"]
    ok = [s for s in skus if s["urgencia"] == "OK"]

    a_comprar = [s for s in skus if s["quantidade_sugerida"] > 0]
    a_comprar.sort(key=lambda s: {"Crítico": 0, "Atenção": 1}.get(s["urgencia"], 2))
    custo_total_sugerido = sum(s["custo_estimado_compra"] for s in a_comprar)

    linhas: list[str] = []
    linhas.append(f"# Relatório de Sugestões de Compra — {payload['data_referencia']}")
    linhas.append("")
    linhas.append(
        "_Relatório gerado em modo mock (sem chamada à API da Anthropic) a partir dos "
        "números calculados em Python. Este sistema apenas recomenda — nenhuma compra é "
        "feita automaticamente._"
    )
    linhas.append("")

    linhas.append("## Resumo Executivo")
    linhas.append("")
    linhas.append(f"- Total de SKUs analisados: **{payload['total_skus_analisados']}**")
    linhas.append(f"- SKUs em risco crítico de ruptura: **{len(criticos)}**")
    linhas.append(f"- SKUs em atenção (próximos do ponto de pedido): **{len(atencao)}**")
    linhas.append(f"- SKUs com excesso de estoque parado: **{len(excesso)}**")
    linhas.append(f"- Custo total estimado das compras sugeridas: **{_formatar_moeda(custo_total_sugerido)}**")
    linhas.append("")

    linhas.append("## Lista Priorizada de Compras")
    linhas.append("")
    if a_comprar:
        linhas.append("| SKU | Produto | Quantidade Sugerida | Fornecedor Recomendado | Custo Estimado | Urgência | Justificativa |")
        linhas.append("|---|---|---|---|---|---|---|")
        for s in a_comprar:
            linhas.append(
                "| {sku} | {produto} | {qtd} | {fornecedor} | {custo} | {urgencia} | {justificativa} |".format(
                    sku=s["sku"],
                    produto=s["produto"],
                    qtd=s["quantidade_sugerida"],
                    fornecedor=s["fornecedor_recomendado"],
                    custo=_formatar_moeda(s["custo_estimado_compra"]),
                    urgencia=s["urgencia"],
                    justificativa=_justificativa_mock(s),
                )
            )
    else:
        linhas.append("Nenhuma compra necessária no momento.")
    linhas.append("")

    linhas.append("## Alertas de Risco")
    linhas.append("")
    if criticos:
        for s in criticos:
            data_ruptura = s.get("data_estimada_ruptura") or "indeterminada (estoque já zerado)"
            linhas.append(
                f"- **{s['sku']} — {s['produto']}**: ruptura estimada em {data_ruptura}. "
                f"{_justificativa_mock(s)}"
            )
            if s.get("tem_multiplos_fornecedores") and s.get("comparativo_fornecedores"):
                comparativo = s["comparativo_fornecedores"]
                partes = [
                    f"{f['fornecedor']} (custo {_formatar_moeda(f['custo_unitario'])}, "
                    f"lead time {f['lead_time_dias']}d, margem "
                    f"{f['margem_percentual'] * 100:.1f}%)"
                    if f.get("margem_percentual") is not None
                    else f"{f['fornecedor']} (custo {_formatar_moeda(f['custo_unitario'])}, lead time {f['lead_time_dias']}d)"
                    for f in comparativo
                ]
                linhas.append(f"  - Fornecedores disponíveis: {'; '.join(partes)}.")
    else:
        linhas.append("Nenhum SKU em risco crítico de ruptura no momento.")
    linhas.append("")

    linhas.append("## Itens sem Ação Necessária")
    linhas.append("")
    if ok:
        linhas.append(f"- **OK ({len(ok)})**: " + ", ".join(f"{s['sku']} ({s['produto']})" for s in ok))
    if excesso:
        linhas.append(
            f"- **Excesso de estoque ({len(excesso)})**: "
            + ", ".join(f"{s['sku']} ({s['produto']}, {s['cobertura_dias']:.0f} dias de cobertura)" for s in excesso)
        )
    if sem_giro:
        linhas.append(f"- **Sem giro ({len(sem_giro)})**: " + ", ".join(f"{s['sku']} ({s['produto']})" for s in sem_giro))
    if not (ok or excesso or sem_giro):
        linhas.append("Todos os SKUs precisam de alguma ação no momento.")
    linhas.append("")

    return "\n".join(linhas)


def gerar_relatorio_markdown(
    resultado: ResultadoAnalise,
    hoje: pd.Timestamp,
    modelo: str | None = None,
) -> str:
    """Gera o relatório final em markdown.

    Usa a API da Anthropic quando ANTHROPIC_API_KEY está definida; caso
    contrário, cai no modo mock (sem custo de API, útil para testar o
    pipeline). Em ambos os casos, os números vêm prontos de `analysis.py`.
    """
    payload = montar_payload(resultado, hoje)

    if not os.environ.get("ANTHROPIC_API_KEY"):
        return _gerar_relatorio_mock(payload)

    return _gerar_relatorio_via_anthropic(payload, modelo or MODELO_PADRAO)
