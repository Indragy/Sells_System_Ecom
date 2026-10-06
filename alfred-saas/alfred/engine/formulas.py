"""Fórmulas determinísticas de reposição de estoque (Fase 2, seção 5 do
prompt original). Funções puras, `Decimal` para todo valor monetário —
nunca `float`. Nenhuma chamada de IA, nenhuma leitura de banco aqui.

Duas fórmulas de estoque de segurança coexistem por decisão documentada
em CLAUDE.md (achada ao comparar com a Planilha_Compras_Profissional.xlsx):
a estatística (regra, por classe ABC) e a de pico de demanda (fallback
para SKU com pouco histórico). `escolher_metodo_estoque_seguranca` decide
qual usar — a decisão nunca é feita em silêncio: quem chama deve
registrar em `avisos` quando o fallback for usado.
"""
from __future__ import annotations

import math
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal

# Z (nível de serviço, distribuição normal padrão, unilateral) por classe
# ABC — valores do prompt original (seção 5.5): A=95%, B=90%, C=85%.
Z_POR_CLASSE_ABC: dict[str, Decimal] = {
    "A": Decimal("1.645"),
    "B": Decimal("1.282"),
    "C": Decimal("1.036"),
}

LIMIAR_DIAS_HISTORICO_PARA_METODO_ESTATISTICO = 30


def escolher_metodo_estoque_seguranca(dias_de_historico: int) -> str:
    """Decide qual método de estoque de segurança usar para um SKU.

    Retorna "estatistico" (regra) ou "fallback_pico_demanda" (SKU com
    menos de `LIMIAR_DIAS_HISTORICO_PARA_METODO_ESTATISTICO` dias de
    venda registrada — desvio-padrão não é confiável com tão pouco
    dado). Quem chama esta função SEMPRE deve sinalizar em `avisos`
    quando o retorno for o fallback — nunca é uma troca silenciosa.
    """
    if dias_de_historico < LIMIAR_DIAS_HISTORICO_PARA_METODO_ESTATISTICO:
        return "fallback_pico_demanda"
    return "estatistico"


def calcular_estoque_seguranca_estatistico(
    desvio_padrao_demanda_diaria: Decimal,
    lead_time_dias: Decimal,
    classe_abc: str,
) -> Decimal:
    """Estoque de segurança = z × desvio-padrão da demanda diária × √lead
    time, com z pelo nível de serviço da classe ABC do SKU."""
    z = Z_POR_CLASSE_ABC[classe_abc]
    raiz_lead_time = Decimal(math.sqrt(float(lead_time_dias)))
    bruto = z * desvio_padrao_demanda_diaria * raiz_lead_time
    return max(bruto, Decimal(0)).to_integral_value(rounding=ROUND_CEILING)


def calcular_estoque_seguranca_fallback_pico_demanda(
    pico_demanda_diaria: Decimal,
    lead_time_maximo_dias: Decimal,
    demanda_diaria_planejada: Decimal,
    lead_time_dias: Decimal,
) -> Decimal:
    """Método da Planilha_Compras_Profissional.xlsx: pior caso de demanda
    no maior lead time já visto do fornecedor, menos o consumo esperado
    no lead time normal. Usado só quando não há histórico suficiente
    para o método estatístico (ver `escolher_metodo_estoque_seguranca`)."""
    bruto = pico_demanda_diaria * lead_time_maximo_dias - demanda_diaria_planejada * lead_time_dias
    return max(bruto, Decimal(0)).to_integral_value(rounding=ROUND_CEILING)


def calcular_ponto_pedido(
    demanda_diaria_planejada: Decimal,
    lead_time_dias: Decimal,
    estoque_seguranca: Decimal,
) -> Decimal:
    """Ponto de pedido = consumo esperado durante o lead time do
    fornecedor + estoque de segurança."""
    bruto = demanda_diaria_planejada * lead_time_dias + estoque_seguranca
    return bruto.to_integral_value(rounding=ROUND_CEILING)


def calcular_quantidade_sugerida(
    demanda_diaria_planejada: Decimal,
    lead_time_dias: Decimal,
    ciclo_revisao_dias: Decimal,
    estoque_seguranca: Decimal,
    estoque_disponivel: Decimal,
    multiplo_embalagem: int,
    pedido_minimo_fornecedor_unidades: int,
) -> int:
    """Quantidade sugerida de compra, respeitando TANTO o múltiplo de
    embalagem QUANTO o pedido mínimo do fornecedor (MOQ) — a planilha só
    respeita o múltiplo; o prompt original (seção 5.7) pede os dois, e é
    isso que esta função faz. Só sugere compra quando o estoque
    disponível está no ponto de pedido ou abaixo dele."""
    ponto_pedido = calcular_ponto_pedido(
        demanda_diaria_planejada, lead_time_dias, estoque_seguranca
    )
    if estoque_disponivel > ponto_pedido:
        return 0

    estoque_alvo = (
        demanda_diaria_planejada * (lead_time_dias + ciclo_revisao_dias) + estoque_seguranca
    ).to_integral_value(rounding=ROUND_CEILING)
    necessidade_bruta = max(estoque_alvo - estoque_disponivel, Decimal(0))
    if necessidade_bruta <= 0:
        return 0

    multiplo = max(int(multiplo_embalagem), 1)
    arredondado_ao_multiplo = math.ceil(necessidade_bruta / multiplo) * multiplo
    return max(arredondado_ao_multiplo, int(pedido_minimo_fornecedor_unidades))


def calcular_lote_economico_compra(
    demanda_anual_unidades: Decimal,
    custo_fazer_pedido_reais: Decimal,
    custo_unitario_reais: Decimal,
    custo_anual_armazenagem_percentual: Decimal,
) -> Decimal:
    """EOQ (Lote Econômico de Compra) — Wilson: √(2 × D × S / H), D =
    demanda anual, S = custo de fazer um pedido, H = custo de manter uma
    unidade em estoque por ano (custo_unitario × % de armazenagem).
    Melhoria registrada em CLAUDE.md, ainda não usada por nenhuma outra
    função deste módulo — disponível para quem quiser comparar a
    quantidade sugerida com o lote ótimo teórico."""
    custo_manter_unidade_ano = custo_unitario_reais * custo_anual_armazenagem_percentual
    if custo_manter_unidade_ano <= 0 or demanda_anual_unidades <= 0:
        return Decimal(0)
    valor = (2 * demanda_anual_unidades * custo_fazer_pedido_reais) / custo_manter_unidade_ano
    return Decimal(math.sqrt(float(valor))).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
