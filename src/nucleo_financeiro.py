"""Núcleo financeiro compartilhado pelos Modos do Alfred.

Só funções puras: recebem números, devolvem números (ou None quando a conta
não existe, ex.: cobertura sem venda). Nenhum valor de taxa, comissão ou
limite mora aqui — tudo vem dos parâmetros por canal (parametros_financeiros.py),
que o dono edita na interface. A IA nunca faz estas contas: chama as
ferramentas que chamam estas funções e só explica o resultado.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass


def _nao_negativo(**valores: float) -> None:
    for nome, valor in valores.items():
        if valor is None or not math.isfinite(float(valor)) or float(valor) < 0:
            raise ValueError(f"'{nome}' precisa ser um número maior ou igual a zero (recebido: {valor}).")


def _percentual(**valores: float) -> None:
    _nao_negativo(**valores)
    for nome, valor in valores.items():
        if float(valor) > 100:
            raise ValueError(f"'{nome}' é um percentual e precisa ficar entre 0 e 100 (recebido: {valor}).")


def custo_desembarcado_unitario(
    quantidade: float,
    preco_unitario_fornecedor: float,
    frete_entrada_total: float = 0.0,
    impostos_entrada_total: float = 0.0,
    outras_taxas_total: float = 0.0,
) -> float:
    """(preço do fornecedor × quantidade + frete de entrada + impostos de
    entrada + outras taxas) ÷ quantidade. Fretes, impostos e taxas são do
    lote inteiro, em R$."""
    _nao_negativo(
        preco_unitario_fornecedor=preco_unitario_fornecedor,
        frete_entrada_total=frete_entrada_total,
        impostos_entrada_total=impostos_entrada_total,
        outras_taxas_total=outras_taxas_total,
    )
    if quantidade is None or quantidade <= 0:
        raise ValueError("'quantidade' precisa ser maior que zero.")
    total = preco_unitario_fornecedor * quantidade + frete_entrada_total + impostos_entrada_total + outras_taxas_total
    return total / quantidade


@dataclass(frozen=True)
class CustosVenda:
    """Custos de vender uma unidade num canal. Percentuais incidem sobre o
    preço de venda; os demais são R$ por unidade."""

    comissao_percentual: float = 0.0
    taxa_fixa_pedido: float = 0.0
    frete_subsidiado: float = 0.0
    imposto_venda_percentual: float = 0.0
    embalagem: float = 0.0
    cac: float = 0.0
    provisao_devolucao_percentual: float = 0.0

    def validar(self) -> None:
        _percentual(
            comissao_percentual=self.comissao_percentual,
            imposto_venda_percentual=self.imposto_venda_percentual,
            provisao_devolucao_percentual=self.provisao_devolucao_percentual,
        )
        _nao_negativo(
            taxa_fixa_pedido=self.taxa_fixa_pedido,
            frete_subsidiado=self.frete_subsidiado,
            embalagem=self.embalagem,
            cac=self.cac,
        )


def deducoes_venda(preco_venda: float, custos: CustosVenda) -> dict[str, float]:
    """Cada custo de vender uma unidade, em R$, já aplicado ao preço."""
    _nao_negativo(preco_venda=preco_venda)
    custos.validar()
    return {
        "comissao": preco_venda * custos.comissao_percentual / 100,
        "taxa_fixa_pedido": custos.taxa_fixa_pedido,
        "frete_subsidiado": custos.frete_subsidiado,
        "imposto_venda": preco_venda * custos.imposto_venda_percentual / 100,
        "embalagem": custos.embalagem,
        "cac": custos.cac,
        "provisao_devolucao": preco_venda * custos.provisao_devolucao_percentual / 100,
    }


def receita_liquida_unitaria(preco_venda: float, custos: CustosVenda) -> float:
    """O que sobra de cada venda depois dos custos de vender (antes de pagar a mercadoria)."""
    return preco_venda - sum(deducoes_venda(preco_venda, custos).values())


def lucro_unitario_real(preco_venda: float, custo_desembarcado: float, custos: CustosVenda) -> dict:
    """Lucro unitário real = preço − custo desembarcado − comissão − taxa fixa
    − frete subsidiado − imposto − embalagem − CAC − provisão de devolução.
    Devolve o lucro e cada parcela, para a recomendação mostrar a conta."""
    _nao_negativo(custo_desembarcado=custo_desembarcado)
    deducoes = deducoes_venda(preco_venda, custos)
    lucro = preco_venda - custo_desembarcado - sum(deducoes.values())
    return {
        "preco_venda": preco_venda,
        "custo_desembarcado": custo_desembarcado,
        "deducoes": deducoes,
        "lucro_unitario": lucro,
        "margem_percentual": margem_percentual(lucro, preco_venda),
        "roi_percentual": roi_percentual(lucro, custo_desembarcado),
    }


def margem_percentual(lucro_unitario: float, preco_venda: float) -> float | None:
    """Lucro ÷ preço de venda, em %. None sem preço."""
    return None if not preco_venda else lucro_unitario / preco_venda * 100


def roi_percentual(lucro_unitario: float, custo_desembarcado: float) -> float | None:
    """Lucro ÷ custo desembarcado, em %. None sem custo."""
    return None if not custo_desembarcado else lucro_unitario / custo_desembarcado * 100


def cobertura_dias(estoque: float, venda_media_diaria: float) -> float | None:
    """Estoque ÷ venda média diária. None quando não há venda (cobertura infinita)."""
    _nao_negativo(estoque=estoque, venda_media_diaria=venda_media_diaria)
    return None if venda_media_diaria == 0 else estoque / venda_media_diaria


def giro(vendas_periodo: float, estoque_medio: float) -> float | None:
    """Vendas no período ÷ estoque médio. None sem estoque médio."""
    _nao_negativo(vendas_periodo=vendas_periodo, estoque_medio=estoque_medio)
    return None if estoque_medio == 0 else vendas_periodo / estoque_medio


def ponto_equilibrio_lote(investimento_total: float, receita_liquida_por_unidade: float) -> int | None:
    """Unidades do lote que precisam ser vendidas para recuperar o dinheiro
    investido. None se cada venda não deixa nada (o lote nunca se paga)."""
    _nao_negativo(investimento_total=investimento_total)
    if receita_liquida_por_unidade <= 0:
        return None
    return math.ceil(investimento_total / receita_liquida_por_unidade - 1e-9)


def payback_lote_dias(
    investimento_total: float,
    receita_liquida_por_unidade: float,
    venda_media_diaria: float,
    lead_time_dias: int,
    prazo_repasse_dias: int,
    prazo_pagamento_fornecedor_dias: int = 0,
) -> int | None:
    """Dias entre pagar o fornecedor e ter o dinheiro do lote de volta.

    O dinheiro volta no dia: chegada (lead time) + dias vendendo até o ponto
    de equilíbrio + prazo de repasse do marketplace. Sai no dia do pagamento
    ao fornecedor. Payback = volta − saída (nunca negativo). None se o lote
    não se paga ou não há venda."""
    _nao_negativo(
        lead_time_dias=lead_time_dias,
        prazo_repasse_dias=prazo_repasse_dias,
        prazo_pagamento_fornecedor_dias=prazo_pagamento_fornecedor_dias,
        venda_media_diaria=venda_media_diaria,
    )
    unidades = ponto_equilibrio_lote(investimento_total, receita_liquida_por_unidade)
    if unidades is None or venda_media_diaria == 0:
        return None
    dia_volta = lead_time_dias + math.ceil(unidades / venda_media_diaria - 1e-9) + prazo_repasse_dias
    return max(dia_volta - prazo_pagamento_fornecedor_dias, 0)


@dataclass(frozen=True)
class SemanaCaixa:
    semana: int
    entradas: float
    saidas: float
    saldo_final: float
    estoque_final: float
    unidades_vendidas: float
    cobertura_dias: float | None
    mercadoria_chegou: bool

    def como_dict(self) -> dict:
        return asdict(self)


def projetar_fluxo_caixa_semanal(
    *,
    caixa_inicial: float,
    estoque_inicial: float,
    quantidade_lote: float,
    custo_lote_total: float,
    prazo_pagamento_fornecedor_dias: int,
    lead_time_dias: int,
    venda_semanal_esperada: float,
    receita_liquida_por_unidade: float,
    prazo_repasse_dias: int,
    semanas: int = 12,
    despesas_fixas_semanais: float = 0.0,
) -> list[SemanaCaixa]:
    """Caixa e estoque semana a semana, antes e depois da chegada do lote.

    Simulação diária (dia 0 = hoje): o lote é pago no dia do prazo de
    pagamento e chega no dia do lead time; vende-se no máximo o que há em
    estoque; cada venda vira dinheiro `prazo_repasse_dias` depois. A
    mercadoria que já está em estoque também gera caixa."""
    _nao_negativo(
        estoque_inicial=estoque_inicial,
        quantidade_lote=quantidade_lote,
        custo_lote_total=custo_lote_total,
        prazo_pagamento_fornecedor_dias=prazo_pagamento_fornecedor_dias,
        lead_time_dias=lead_time_dias,
        venda_semanal_esperada=venda_semanal_esperada,
        prazo_repasse_dias=prazo_repasse_dias,
        despesas_fixas_semanais=despesas_fixas_semanais,
    )
    if semanas <= 0:
        raise ValueError("'semanas' precisa ser maior que zero.")
    dias = semanas * 7
    venda_diaria = venda_semanal_esperada / 7
    recebimentos = [0.0] * (dias + prazo_repasse_dias + 1)
    estoque = float(estoque_inicial)
    saldo = float(caixa_inicial)
    resultado: list[SemanaCaixa] = []
    entradas = saidas = vendidas = 0.0
    chegou = False
    for dia in range(dias):
        if dia == lead_time_dias:
            estoque += quantidade_lote
            chegou = True
        if dia == prazo_pagamento_fornecedor_dias:
            saidas += custo_lote_total
        venda = min(estoque, venda_diaria)
        estoque -= venda
        vendidas += venda
        recebimentos[dia + prazo_repasse_dias] += venda * receita_liquida_por_unidade
        entradas += recebimentos[dia]
        if dia % 7 == 6:
            saidas += despesas_fixas_semanais
            saldo += entradas - saidas
            resultado.append(
                SemanaCaixa(
                    semana=dia // 7 + 1,
                    entradas=round(entradas, 2),
                    saidas=round(saidas, 2),
                    saldo_final=round(saldo, 2),
                    estoque_final=round(estoque, 2),
                    unidades_vendidas=round(vendidas, 2),
                    cobertura_dias=None if venda_diaria == 0 else round(estoque / venda_diaria, 1),
                    mercadoria_chegou=chegou,
                )
            )
            entradas = saidas = vendidas = 0.0
    return resultado
