"""Despesas fixas operacionais — a lacuna encontrada ao comparar com a
aba "Custos Operacionais" da Planilha_Compras_Profissional.xlsx.

Até aqui, a saúde financeira do plano de compras (ver prompt original,
seção 2 e `alfred_legado.src.analysis.calcular_indicadores_financeiros`
no Alfred de produção) só compara faturamento contra custo de fornecedor
(COGS) — nunca aluguel, folha, etc. Isso pode fazer um "saldo projetado"
parecer saudável mesmo quando a empresa, olhando o todo, não é. Este
módulo não substitui nada: soma às despesas fixas ao cálculo já
existente, nunca recalcula o que já era determinístico.
"""
from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field


class DespesaFixa(BaseModel):
    """Um item de despesa fixa mensal (aluguel, folha+encargos etc.)."""

    nome: str
    valor_mensal_reais: Decimal = Field(ge=0)
    observacao: str | None = None


def calcular_despesas_fixas_mensais(despesas: list[DespesaFixa]) -> Decimal:
    """Soma simples de todas as despesas fixas mensais cadastradas."""
    return sum((d.valor_mensal_reais for d in despesas), Decimal(0))


def calcular_saldo_real_apos_compras(
    saldo_projetado_apos_compras_reais: Decimal,
    despesas_fixas_mensais_reais: Decimal,
) -> Decimal:
    """O saldo que o motor de compras já calcula (faturamento projetado
    menos o custo mensalizado das compras sugeridas) ainda não inclui
    despesa fixa nenhuma. Esta função só subtrai a despesa fixa do
    saldo já calculado — nunca refaz a conta de compras."""
    return saldo_projetado_apos_compras_reais - despesas_fixas_mensais_reais


def classificar_saude_financeira_real(saldo_real_apos_compras_reais: Decimal) -> str:
    """Classificação simples e explícita: negativo = a empresa gasta mais
    do que fatura mesmo sem considerar a compra; positivo = sobra caixa
    depois de pagar a compra sugerida E as despesas fixas do mês."""
    if saldo_real_apos_compras_reais < 0:
        return "deficit"
    return "superavit"
