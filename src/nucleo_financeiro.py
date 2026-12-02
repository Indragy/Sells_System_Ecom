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


# ---------------------------------------------------------------- Fase II


def lote_economico(demanda_anual: float, custo_por_pedido: float, custo_manter_unitario_ano: float) -> int:
    """Lote econômico de compra (EOQ) = √(2·D·S/H), arredondado para cima.
    Recusa entradas que tornam a conta sem sentido (H ou D ≤ 0)."""
    _nao_negativo(custo_por_pedido=custo_por_pedido)
    if demanda_anual <= 0:
        raise ValueError("demanda anual precisa ser maior que zero")
    if custo_manter_unitario_ano <= 0:
        raise ValueError("custo de manter 1 unidade por ano precisa ser maior que zero (senão o lote seria infinito)")
    return math.ceil(math.sqrt(2 * demanda_anual * custo_por_pedido / custo_manter_unitario_ano) - 1e-9)


def custo_aquisicao_fiscal(
    *,
    preco_unitario: float,
    quantidade: float,
    frete_total: float = 0.0,
    ipi_percentual: float | None = None,
    icms_interestadual_percentual: float | None = None,
    icms_interno_percentual: float | None = None,
    mva_percentual: float | None = None,
    outras_despesas_total: float = 0.0,
    regime: str = "simples",
    credito_icms_percentual: float | None = None,
) -> dict:
    """Custo real por unidade com IPI e ICMS-ST, só com alíquotas INFORMADAS.

    Fórmula (declarada nas premissas): ICMS próprio = (mercadoria + frete) ×
    alíquota interestadual; base ST = (mercadoria + IPI + frete) × (1 + MVA);
    ST = base ST × alíquota interna − ICMS próprio. No Simples Nacional não
    há crédito; em regime com crédito, o crédito informado reduz o custo.
    Alíquota que faltar vira lacuna — nunca um número inventado.
    """
    _nao_negativo(preco_unitario=preco_unitario, frete_total=frete_total, outras_despesas_total=outras_despesas_total)
    if quantidade <= 0:
        raise ValueError("quantidade precisa ser maior que zero")
    lacunas: list[str] = []
    frete_un = frete_total / quantidade
    outras_un = outras_despesas_total / quantidade
    if ipi_percentual is None:
        lacunas.append("IPI não informado (considerado 0 — confira na NF-e/TIPI)")
    ipi_un = preco_unitario * (ipi_percentual or 0) / 100
    st_un = None
    icms_proprio_un = None
    faltam_st = [
        nome
        for nome, valor in (
            ("MVA", mva_percentual),
            ("alíquota interestadual", icms_interestadual_percentual),
            ("alíquota interna", icms_interno_percentual),
        )
        if valor is None
    ]
    if faltam_st:
        lacunas.append(
            "ICMS-ST não calculado: falta " + ", ".join(faltam_st) + " (veja o protocolo/convênio do produto)"
        )
    else:
        icms_proprio_un = (preco_unitario + frete_un) * icms_interestadual_percentual / 100
        base_st = (preco_unitario + ipi_un + frete_un) * (1 + mva_percentual / 100)
        st_un = max(base_st * icms_interno_percentual / 100 - icms_proprio_un, 0.0)
    credito_un = 0.0
    if regime != "simples":
        if credito_icms_percentual is None:
            lacunas.append("regime com crédito, mas o percentual de crédito de ICMS não foi informado (considerado 0)")
        else:
            credito_un = (preco_unitario + frete_un) * credito_icms_percentual / 100
    custo = preco_unitario + ipi_un + frete_un + outras_un + (st_un or 0.0) - credito_un
    return {
        "custo_unitario": round(custo, 2),
        "ipi_unitario": round(ipi_un, 2),
        "frete_unitario": round(frete_un, 2),
        "icms_proprio_unitario": None if icms_proprio_un is None else round(icms_proprio_un, 2),
        "icms_st_unitario": None if st_un is None else round(st_un, 2),
        "credito_icms_unitario": round(credito_un, 2),
        "premissas": [
            "ICMS próprio = (mercadoria + frete) × alíquota interestadual",
            "base ST = (mercadoria + IPI + frete) × (1 + MVA)",
            "ST = base ST × alíquota interna − ICMS próprio",
            "Simples Nacional: sem crédito de ICMS"
            if regime == "simples"
            else "crédito de ICMS informado reduz o custo",
            "DIFAL não se aplica a compra para revenda com ST; confirme a regra do seu estado com o contador",
        ],
        "lacunas": lacunas,
    }


def alocar_estoque_compartilhado(
    estoque_fisico: float,
    demanda_diaria_por_canal: dict[str, float],
    *,
    lead_time_dias: float,
    publicado_por_canal: dict[str, float] | None = None,
) -> dict:
    """Divide o estoque físico entre canais na proporção da venda diária
    (arredondando sem passar do físico), mede a ruptura antes da reposição
    chegar e o risco de vender sem estoque (anunciado > físico)."""
    _nao_negativo(estoque_fisico=estoque_fisico, lead_time_dias=lead_time_dias)
    total = sum(max(v, 0) for v in demanda_diaria_por_canal.values())
    alocacao: dict[str, int] = {}
    if total > 0:
        brutos = {c: estoque_fisico * max(v, 0) / total for c, v in demanda_diaria_por_canal.items()}
        alocacao = {c: math.floor(v) for c, v in brutos.items()}
        sobra = int(estoque_fisico) - sum(alocacao.values())
        for c in sorted(brutos, key=lambda k: brutos[k] - alocacao[k], reverse=True)[: max(sobra, 0)]:
            alocacao[c] += 1
    cobertura = cobertura_dias(estoque_fisico, total) if total > 0 else None
    dias_sem = max(lead_time_dias - cobertura, 0.0) if cobertura is not None else None
    publicado = sum((publicado_por_canal or {}).values())
    return {
        "alocacao": alocacao,
        "cobertura_dias": None if cobertura is None else round(cobertura, 1),
        "risco_ruptura": bool(dias_sem),
        "dias_sem_estoque": None if dias_sem is None else round(dias_sem, 1),
        "vendas_perdidas_estimadas": None if dias_sem is None else round(dias_sem * total),
        "estoque_publicado_total": publicado,
        "risco_venda_sem_estoque": publicado > estoque_fisico,
        "recomendacao": (
            "Sincronize o estoque publicado com o físico (ou use estoque compartilhado no integrador): "
            f"anunciado {publicado:g} un. contra {estoque_fisico:g} físicas."
            if publicado > estoque_fisico
            else None
        ),
    }
