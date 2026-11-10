"""Documentos em markdown montados 100% em Python a partir do payload
(análise de vendas, de estoque, plano de compras com alertas e
rastreabilidade, relatório sem IA e documentos do backtest). A IA nunca
escreve estas tabelas."""

from __future__ import annotations

import pandas as pd

NOMES_DOCUMENTOS = ("analise_vendas.md", "analise_estoque.md", "plano_de_compras.md")


def _construir_doc_backtest(payload: dict) -> str:
    """Relatório em markdown do backtest — sempre com as premissas junto do
    número (nunca um R$ sem a estimativa que o sustenta, ver
    `backtest.PREMISSAS_BACKTEST`)."""
    por_sku = payload.get("por_sku") or []
    com_ruptura_evitada = sorted(
        (s for s in por_sku if s.get("dias_ruptura_evitados", 0) > 0),
        key=lambda s: s.get("r_evitado_ruptura_reais", 0.0),
        reverse=True,
    )
    com_excesso_evitavel = sorted(
        (s for s in por_sku if s.get("r_evitado_excesso_reais", 0.0) > 0),
        key=lambda s: s.get("r_evitado_excesso_reais", 0.0),
        reverse=True,
    )

    linhas = [
        f"# Backtest — últimos {payload.get('janela_dias', 0)} dias (referência: {payload.get('data_referencia')})",
        "",
        '_Estimativa, não um valor medido/realizado — ver "Premissas" no final deste '
        "relatório antes de usar estes números numa decisão._",
        "",
        f"- R$ evitado em ruptura (lucro não perdido): **{_formatar_moeda(payload.get('r_evitado_ruptura_reais'))}**",
        f"- R$ evitado em capital parado em excesso: **{_formatar_moeda(payload.get('r_evitado_excesso_reais'))}**",
        f"- Dias de ruptura evitados no total: **{payload.get('dias_ruptura_evitados_total', 0)}**",
        "",
    ]

    linhas.append("## SKUs com Ruptura Evitada")
    linhas.append("")
    if com_ruptura_evitada:
        linhas.append("| SKU | Produto | Dias de Ruptura Evitados | R$ Evitado |")
        linhas.append("|---|---|---|---|")
        for s in com_ruptura_evitada:
            linhas.append(
                f"| {s['sku']} | {s['produto']} | {s['dias_ruptura_evitados']} | "
                f"{_formatar_moeda(s['r_evitado_ruptura_reais'])} |"
            )
    else:
        linhas.append("Nenhum SKU teria evitado ruptura nesta janela.")
    linhas.append("")

    linhas.append("## SKUs com Capital em Excesso Evitável")
    linhas.append("")
    if com_excesso_evitavel:
        linhas.append("| SKU | Produto | Capital Evitável |")
        linhas.append("|---|---|---|")
        for s in com_excesso_evitavel:
            linhas.append(f"| {s['sku']} | {s['produto']} | {_formatar_moeda(s['r_evitado_excesso_reais'])} |")
    else:
        linhas.append("Nenhum SKU com capital em excesso evitável identificado nesta janela.")
    linhas.append("")

    linhas.append("## Premissas desta Estimativa")
    linhas.append("")
    for premissa in payload.get("premissas") or []:
        linhas.append(f"- {premissa}")

    return "\n".join(linhas)


NOMES_METODO_BACKTEST_COMPARATIVO = {
    "novo": "previsão nova (sazonalidade/tendência/calendário)",
    "baseline": "média móvel atual",
    "empate": "empate",
}


def _construir_doc_backtest_comparativo(payload: dict) -> str:
    """Relatório em markdown do backtest comparativo (Parte 2 da Fase 2):
    baseline (média móvel) x novo (previsão), lado a lado, com o veredito
    e os casos em que o método novo perdeu — nunca escondidos (ver
    `backtest.PREMISSAS_BACKTEST_COMPARATIVO` e o critério de aprovação
    2.6 do plano)."""
    totais = payload.get("totais") or {}
    por_categoria = payload.get("por_categoria") or []
    por_sku = payload.get("por_sku") or []
    metodo_vencedor = payload.get("metodo_vencedor", "empate")
    rotulo_vencedor = NOMES_METODO_BACKTEST_COMPARATIVO.get(metodo_vencedor, metodo_vencedor)

    linhas = [
        f"# Backtest Comparativo — janela de {payload.get('janela_dias', 0)} dias, "
        f"checkpoints a cada {payload.get('passo_dias', 0)} dias (referência: {payload.get('data_referencia')})",
        "",
        '_Estimativa, não um valor medido/realizado — ver "Premissas" no final deste '
        "relatório antes de usar estes números numa decisão._",
        "",
        f"**Método vencedor na métrica de negócio: {rotulo_vencedor}.**",
        "",
        "| Métrica | Baseline (média móvel) | Novo (previsão) |",
        "|---|---|---|",
        f"| WAPE | {_formatar_percentual((totais.get('wape_baseline') or 0.0) * 100)}% | "
        f"{_formatar_percentual((totais.get('wape_novo') or 0.0) * 100)}% |",
        f"| Viés (previsto − real, médio/dia) | {_formatar_numero_pt(totais.get('bias_baseline') or 0.0, 2)} | "
        f"{_formatar_numero_pt(totais.get('bias_novo') or 0.0, 2)} |",
        f"| R$ evitado em ruptura | {_formatar_moeda(totais.get('r_evitado_ruptura_baseline'))} | "
        f"{_formatar_moeda(totais.get('r_evitado_ruptura_novo'))} |",
        f"| R$ evitado em excesso | {_formatar_moeda(totais.get('r_evitado_excesso_baseline'))} | "
        f"{_formatar_moeda(totais.get('r_evitado_excesso_novo'))} |",
        f"| **R$ de negócio total** | **{_formatar_moeda(totais.get('r_negocio_total_baseline'))}** | "
        f"**{_formatar_moeda(totais.get('r_negocio_total_novo'))}** |",
        "",
    ]

    linhas.append("## Por Categoria")
    linhas.append("")
    if por_categoria:
        linhas.append(
            "| Categoria | SKUs | WAPE Baseline | WAPE Novo | R$ Negócio Baseline | R$ Negócio Novo | Vencedor |"
        )
        linhas.append("|---|---|---|---|---|---|---|")
        for c in por_categoria:
            linhas.append(
                "| {categoria} | {n} | {wb}% | {wn}% | {rb} | {rn} | {vencedor} |".format(
                    categoria=c["categoria"],
                    n=c["n_skus"],
                    wb=_formatar_percentual(c.get("wape_baseline", 0.0) * 100),
                    wn=_formatar_percentual(c.get("wape_novo", 0.0) * 100),
                    rb=_formatar_moeda(c.get("r_negocio_total_baseline")),
                    rn=_formatar_moeda(c.get("r_negocio_total_novo")),
                    vencedor=NOMES_METODO_BACKTEST_COMPARATIVO.get(
                        c.get("metodo_vencedor_categoria"), c.get("metodo_vencedor_categoria")
                    ),
                )
            )
    else:
        linhas.append("Nenhuma categoria avaliada nesta janela.")
    linhas.append("")

    perderam = sorted(
        (s for s in por_sku if s.get("r_negocio_total_novo", 0.0) < s.get("r_negocio_total_baseline", 0.0)),
        key=lambda s: s.get("r_negocio_total_baseline", 0.0) - s.get("r_negocio_total_novo", 0.0),
        reverse=True,
    )
    linhas.append("## SKUs em que a Previsão Nova Perdeu (sem maquiagem)")
    linhas.append("")
    if perderam:
        linhas.append(
            "_Nesses SKUs, a média móvel continua sendo usada como fallback automático "
            "(ver `analysis.py`) até o método novo melhorar nesse segmento._"
        )
        linhas.append("")
        linhas.append("| SKU | Categoria | R$ Negócio Baseline | R$ Negócio Novo | Diferença |")
        linhas.append("|---|---|---|---|---|")
        for s in perderam:
            diferenca = s.get("r_negocio_total_baseline", 0.0) - s.get("r_negocio_total_novo", 0.0)
            linhas.append(
                f"| {s['sku']} | {s.get('categoria', '')} | "
                f"{_formatar_moeda(s.get('r_negocio_total_baseline'))} | "
                f"{_formatar_moeda(s.get('r_negocio_total_novo'))} | {_formatar_moeda(diferenca)} |"
            )
    else:
        linhas.append("Nenhum SKU em que a previsão nova tenha perdido da média móvel nesta janela.")
    linhas.append("")

    linhas.append("## Premissas desta Estimativa")
    linhas.append("")
    for premissa in payload.get("premissas") or []:
        linhas.append(f"- {premissa}")

    return "\n".join(linhas)


def _formatar_moeda(valor: float | None) -> str:
    if valor is None:
        return "N/D"
    return f"R$ {valor:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def _formatar_percentual(valor: float) -> str:
    """Mesmo arredondamento usado pelo painel (public/index.html, função
    number(): até 2 casas decimais, sem zeros à direita) — formatar o teto
    de orçamento com `.0f` aqui e com 2 casas lá fazia os dois lados
    mostrarem números diferentes para o mesmo valor (ex.: 20,5% pedido
    virava "20%" no documento e "20,5%" no painel)."""
    texto = f"{valor:.2f}".rstrip("0").rstrip(".")
    return texto.replace(".", ",")


NOMES_MES_PT = {
    1: "janeiro",
    2: "fevereiro",
    3: "março",
    4: "abril",
    5: "maio",
    6: "junho",
    7: "julho",
    8: "agosto",
    9: "setembro",
    10: "outubro",
    11: "novembro",
    12: "dezembro",
}


def _formatar_numero_pt(valor: float, casas: int = 1) -> str:
    return f"{valor:.{casas}f}".replace(".", ",")


def _frase_fatores_previsao(sku: dict, hoje: pd.Timestamp | None = None) -> str | None:
    """Monta a frase que cita os fatores de previsão de fato aplicados a
    este SKU, com os números usados — nunca um ajuste "invisível". Lê
    apenas `fatores_previsao` (ver `forecast.PrevisaoDemanda.fatores`),
    nunca recalcula nada. Devolve None quando não há nada relevante para
    citar (ex.: SKU sem histórico suficiente para a previsão ter rodado)."""
    fatores = sku.get("fatores_previsao") or {}
    previsao = sku.get("previsao_demanda_diaria")
    if not fatores or previsao is None:
        return None

    if sku.get("metodo_previsao") == "croston_sba":
        return (
            f"Demanda intermitente (poucos dias de venda) — previsão de {_formatar_numero_pt(previsao)}/dia "
            "pelo método Croston/SBA."
        )

    partes = []
    demanda_base = fatores.get("demanda_base")
    if demanda_base is not None:
        partes.append(f"demanda base {_formatar_numero_pt(demanda_base)}/dia")

    tendencia = fatores.get("tendencia")
    if tendencia is not None and abs(tendencia - 1.0) > 0.01:
        sinal = "alta" if tendencia > 1.0 else "queda"
        partes.append(f"tendência de {sinal} ({_formatar_numero_pt(tendencia, 2)}x)")

    sazonal_anual = fatores.get("sazonal_anual")
    if sazonal_anual is not None and abs(sazonal_anual - 1.0) > 0.01:
        mes = NOMES_MES_PT.get(hoje.month) if hoje is not None else None
        rotulo = f"fator sazonal de {mes}" if mes else "fator sazonal do mês"
        partes.append(f"{rotulo} {_formatar_numero_pt(sazonal_anual, 2)}")

    sazonal_semanal = fatores.get("sazonal_semanal")
    if sazonal_semanal is not None and abs(sazonal_semanal - 1.0) > 0.01:
        partes.append(f"fator sazonal do dia da semana {_formatar_numero_pt(sazonal_semanal, 2)}")

    evento = fatores.get("evento")
    fator_evento = fatores.get("fator_evento")
    if evento and fator_evento is not None:
        partes.append(f"evento '{evento}' {_formatar_numero_pt(fator_evento, 2)}x")

    promocao_lift = fatores.get("promocao_lift")
    if promocao_lift is not None:
        partes.append(f"promoção ativa {promocao_lift * 100:+.0f}%".replace(".", ","))

    if not partes:
        return None
    return ", ".join(partes) + f", previsão {_formatar_numero_pt(previsao)}/dia."


ROTULOS_CONFIANCA_PREVISAO = {"alta": "alta", "media": "média", "baixa": "baixa"}


def _previsao_com_confianca(sku: dict) -> str:
    previsao = sku.get("previsao_demanda_diaria")
    confianca = sku.get("confianca_previsao")
    if previsao is None or confianca is None:
        return "N/D"
    rotulo = ROTULOS_CONFIANCA_PREVISAO.get(confianca, confianca)
    return f"{_formatar_numero_pt(previsao)}/dia ({rotulo})"


def _motivo_confianca_baixa(sku: dict) -> str:
    """Explica por que a previsão deste SKU tem confiança baixa (ver regra
    explícita em `forecast.determinar_confianca`) — nunca um "parece
    arriscado" vago da IA."""
    avisos = sku.get("avisos_previsao") or []
    if avisos:
        return "; ".join(avisos)
    if sku.get("metodo_previsao") == "croston_sba":
        return "demanda intermitente (poucos dias de venda) — previsão pelo método Croston/SBA"
    return "histórico curto ou previsão com erro histórico alto"


def _justificativa(sku: dict, hoje: pd.Timestamp | None = None) -> str:
    urgencia = sku["urgencia"]
    cobertura = sku.get("cobertura_dias")
    lead_time = sku.get("lead_time_dias")

    if urgencia == "Crítico":
        if sku.get("estoque_atual", 0) <= 0:
            base = "Estoque zerado com demanda ativa; compra necessária imediatamente."
        else:
            base = (
                f"Cobertura de {cobertura:.1f} dia(s), menor que o lead time do fornecedor "
                f"({lead_time} dias) — risco de ruptura antes da chegada de um novo pedido."
            )
    elif urgencia == "Atenção":
        base = (
            f"Estoque já atingiu o ponto de pedido (cobertura de {cobertura:.1f} dias); "
            f"ainda há tempo dentro do lead time de {lead_time} dias, mas é hora de comprar."
        )
    else:
        base = "Sem urgência de compra no momento."

    fatores = _frase_fatores_previsao(sku, hoje)
    return f"{base} {fatores}" if fatores else base


def _texto_cobertura(cobertura_dias: float | None) -> str:
    """Produto sem venda no período tem cobertura vazia (None): não é um
    número de dias, é "sem venda" — antes isso derrubava o relatório."""
    if cobertura_dias is None:
        return "sem venda no período, cobertura indefinida"
    return f"{cobertura_dias:.0f} dias de cobertura"


def _gerar_relatorio_mock(payload: dict) -> str:
    """Gera um markdown básico diretamente a partir dos dados, sem chamar
    nenhuma API. Usado quando ANTHROPIC_API_KEY não está definida."""
    hoje = pd.Timestamp(payload["data_referencia"])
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
        linhas.append(
            "| SKU | Produto | Quantidade Sugerida | Fornecedor Recomendado "
            "| Custo Estimado | Urgência | Justificativa |"
        )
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
                    justificativa=_justificativa(s, hoje),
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
                f"- **{s['sku']} — {s['produto']}**: ruptura estimada em {data_ruptura}. {_justificativa(s, hoje)}"
            )
            if s.get("tem_multiplos_fornecedores") and s.get("comparativo_fornecedores"):
                comparativo = s["comparativo_fornecedores"]
                partes = [
                    f"{f['fornecedor']} (custo {_formatar_moeda(f['custo_unitario'])}, "
                    f"lead time {f['lead_time_dias']}d, margem "
                    f"{f['margem_percentual'] * 100:.1f}%)"
                    if f.get("margem_percentual") is not None
                    else f"{f['fornecedor']} (custo {_formatar_moeda(f['custo_unitario'])}, "
                    f"lead time {f['lead_time_dias']}d)"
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
            + ", ".join(f"{s['sku']} ({s['produto']}, {_texto_cobertura(s['cobertura_dias'])})" for s in excesso)
        )
    if sem_giro:
        linhas.append(
            f"- **Sem giro ({len(sem_giro)})**: " + ", ".join(f"{s['sku']} ({s['produto']})" for s in sem_giro)
        )
    if not (ok or excesso or sem_giro):
        linhas.append("Todos os SKUs precisam de alguma ação no momento.")
    linhas.append("")

    return "\n".join(linhas)


# ---------------------------------------------------------------------------
# Modo chat: mesma regra de sempre (contas só em Python, IA só prioriza,
# justifica e redige), mas com histórico de conversa e três documentos
# markdown separados em vez de um relatório único. Usado por api/index.py.
# ---------------------------------------------------------------------------


def _construir_doc_vendas(payload: dict) -> str:
    skus = sorted(payload["skus"], key=lambda s: -s["velocidade_referencia"])
    linhas = [
        f"# Análise de Vendas — {payload['data_referencia']}",
        "",
        "_Números calculados em Python (médias móveis de 7/14/30 dias, por canal e total) — "
        "não recalculados nem reescritos pela IA._",
        "",
        "| SKU | Produto | Vel. 7d (un/dia) | Vel. 14d | Vel. 30d | Vel. Referência |",
        "|---|---|---|---|---|---|",
    ]
    for s in skus:
        linhas.append(
            f"| {s['sku']} | {s['produto']} | {s['velocidade_7d_total']:.2f} | "
            f"{s['velocidade_14d_total']:.2f} | {s['velocidade_30d_total']:.2f} | "
            f"{s['velocidade_referencia']:.2f} |"
        )
    linhas.append("")
    destaques = skus[:3]
    linhas.append("## Destaques")
    linhas.append("Maior velocidade de venda: " + ", ".join(f"{s['sku']} ({s['produto']})" for s in destaques) + ".")
    sem_venda = [s for s in skus if s["velocidade_referencia"] == 0]
    if sem_venda:
        linhas.append("")
        linhas.append(
            "SKUs sem vendas recentes (fora das janelas de 7/14/30 dias): "
            + ", ".join(f"{s['sku']} ({s['produto']})" for s in sem_venda)
            + "."
        )
    return "\n".join(linhas)


def _construir_doc_estoque(payload: dict) -> str:
    skus = sorted(
        payload["skus"],
        key=lambda s: (s["cobertura_dias"] is None, s["cobertura_dias"] or 0),
    )
    linhas = [
        f"# Análise de Estoque — {payload['data_referencia']}",
        "",
        "_Cobertura calculada em Python (estoque atual / velocidade de referência) — "
        "não recalculada nem reescrita pela IA._",
        "",
        "| SKU | Produto | Estoque Atual | Estoque Mínimo | Cobertura (dias) | Ruptura Estimada | Classificação |",
        "|---|---|---|---|---|---|---|",
    ]
    for s in skus:
        cobertura = f"{s['cobertura_dias']:.1f}" if s["cobertura_dias"] is not None else "N/D"
        ruptura = s.get("data_estimada_ruptura") or "N/D"
        linhas.append(
            f"| {s['sku']} | {s['produto']} | {s['estoque_atual']} | {s['estoque_minimo']} | "
            f"{cobertura} | {ruptura} | {s['urgencia']} |"
        )
    return "\n".join(linhas)


CLASSIFICACAO_SAUDE_COMPRA_LABELS = {
    "saudavel": "Saudável",
    "atencao": "Atenção",
    "critico": "Crítico",
    "sem_referencia": "Sem Referência",
}


def _secao_saude_financeira(financeiro: dict) -> list[str]:
    """Seção que compara o faturamento com o custo das compras sugeridas — para
    que a sugestão nunca apareça sem contexto de quanto a empresa fatura. Todo
    número aqui vem de `analysis.calcular_indicadores_financeiros`; nada é
    calculado ou ajustado neste arquivo."""
    if not financeiro:
        return []

    classificacao = financeiro.get("classificacao_saude_compra", "sem_referencia")
    rotulo = CLASSIFICACAO_SAUDE_COMPRA_LABELS.get(classificacao, classificacao)
    percentual = financeiro.get("percentual_faturamento_comprometido")
    horizonte = financeiro.get("horizonte_projecao_dias", 30)
    custo_bruto = financeiro.get("custo_total_compras_sugeridas")
    custo_mensalizado = financeiro.get("custo_mensalizado_compras_sugeridas", custo_bruto)

    linhas = [
        "## Saúde Financeira da Compra",
        "",
        f"- Faturamento do período analisado ({financeiro.get('dias_periodo_analisado', 0)} dias): "
        f"**{_formatar_moeda(financeiro.get('faturamento_total_periodo'))}**",
        f"- Faturamento projetado para os próximos {horizonte} dias (no ritmo atual de vendas): "
        f"**{_formatar_moeda(financeiro.get('faturamento_projetado_horizonte'))}**",
        f"- Desembolso imediato necessário para fechar todos os pedidos sugeridos: **{_formatar_moeda(custo_bruto)}**",
    ]

    if custo_mensalizado is not None and custo_bruto is not None and abs(custo_mensalizado - custo_bruto) > 0.01:
        linhas.append(
            f"- Impacto mensal equivalente: **{_formatar_moeda(custo_mensalizado)}** — quando o pedido "
            "mínimo de um fornecedor obriga a comprar mais do que o necessário para "
            f"{horizonte} dias, essa compra dura mais tempo em estoque; por isso o custo é "
            "rateado pelo período real que ela cobre, em vez de jogado inteiro contra um único "
            "mês de faturamento (o que exageraria o risco)."
        )

    linhas.append(
        f"- Saldo projetado após as compras: **{_formatar_moeda(financeiro.get('saldo_projetado_apos_compras'))}**"
    )

    capital_total = financeiro.get("capital_total_imobilizado_reais")
    capital_excesso = financeiro.get("capital_em_excesso_reais")
    if capital_total is not None:
        linhas.append(f"- Capital total imobilizado em estoque hoje: **{_formatar_moeda(capital_total)}**")
        if capital_excesso:
            linhas.append(
                f"  - Desse total, **{_formatar_moeda(capital_excesso)}** está parado em itens sem giro "
                '("Excesso") — ver seção "Capital Parado" abaixo.'
            )

    if percentual is not None:
        linhas.append(
            f"- O impacto mensal das compras sugeridas representa **{percentual:.1f}%** do faturamento "
            f"projetado — classificação: **{rotulo}**."
        )
    else:
        linhas.append(
            "- Não há vendas suficientes no período para projetar faturamento e comparar com o "
            f"custo da compra — classificação: **{rotulo}**."
        )

    if classificacao == "critico":
        linhas.append(
            "  - **Atenção**: mesmo já considerando que compras grandes (por pedido mínimo do "
            "fornecedor) duram vários meses, o impacto mensal ainda ultrapassa o faturamento "
            "projetado. Isso costuma acontecer quando vários SKUs estão críticos ao mesmo tempo, "
            "ou o faturamento do período é baixo. Considere priorizar primeiro os itens "
            '"Crítico" da tabela abaixo, negociar prazo de pagamento com fornecedores, ou '
            "revisar se todas as quantidades sugeridas realmente precisam ser compradas de uma vez."
        )
    elif custo_mensalizado is not None and custo_bruto is not None and custo_mensalizado < custo_bruto:
        linhas.append(
            "  - O desembolso imediato pode parecer alto isoladamente, mas como essas compras vão "
            "durar vários meses em estoque, o impacto real no caixa mensal é saudável."
        )

    teto = financeiro.get("teto_orcamento_percentual")
    if teto is not None:
        aviso = financeiro.get("teto_orcamento_aviso")
        if aviso:
            linhas.append(f"- **Teto de orçamento pedido ({_formatar_percentual(teto)}% do faturamento)**: {aviso}")
        else:
            percentual_antes = financeiro.get("percentual_faturamento_comprometido_antes_do_teto")
            n_adiados = financeiro.get("n_skus_adiados_por_orcamento", 0)
            valor_adiado = financeiro.get("valor_adiado_por_orcamento", 0.0)
            linhas.append(
                f"- **Plano ajustado ao teto de {_formatar_percentual(teto)}% do faturamento "
                "que você definiu.** Sem esse "
                f"teto, o plano completo comprometeria "
                f"{f'{percentual_antes:.1f}%' if percentual_antes is not None else 'mais'} do faturamento "
                f"projetado. Pra caber no limite, **{n_adiados} SKU(s)** foram adiados desta rodada "
                f'(ver seção "Adiado por Orçamento" abaixo) — valor adiado: '
                f"**{_formatar_moeda(valor_adiado)}**. Nenhum SKU teve a quantidade reduzida pela "
                "metade: ou a compra inteira entra no plano, ou fica pra próxima rodada."
            )

    linhas.append("")
    return linhas


def _secao_alertas(skus: list[dict]) -> list[str]:
    """Alertas calculados em analysis.py (fornecedor que não chega a tempo,
    curva A com um só fornecedor, trânsito sem data, pedido mínimo que força
    excesso), um bloco por SKU, na ordem de prioridade do plano."""
    com_alerta = [s for s in skus if s.get("alertas")]
    if not com_alerta:
        return []
    linhas = ["", "## Alertas", ""]
    for s in com_alerta:
        for alerta in s["alertas"]:
            linhas.append(f"- **{s['sku']}** ({s.get('classe_abc') or '-'}): {alerta}")
    return linhas


def _secao_rastreabilidade(a_comprar: list[dict]) -> list[str]:
    """Item 17: para cada SKU com compra sugerida, de onde veio o número —
    dados usados, conta passo a passo, regra aplicada, fornecedor escolhido
    e alternativas descartadas. Texto montado em Python a partir de
    `rastreabilidade` (calculada em analysis.decidir_compra)."""
    if not a_comprar:
        return []
    linhas = [
        "",
        "## Rastreabilidade das Sugestões",
        "",
        "_De onde vem cada quantidade: dados usados, regra aplicada e escolha do fornecedor._",
    ]
    for s in a_comprar:
        r = s.get("rastreabilidade") or {}
        d = r.get("dados") or {}
        if not r:
            continue
        linhas.append("")
        linhas.append(f"### {s['sku']} — {s.get('produto', '')}")
        linhas.append(
            f"- **Dados usados:** venda média {_formatar_numero_pt(d.get('venda_media_diaria_30d', 0), 2)}/dia "
            f"(últimos 30 dias); previsão usada {_formatar_numero_pt(d.get('previsao_usada_por_dia', 0), 2)}/dia; "
            f"disponível {d.get('estoque_disponivel')}; em trânsito {d.get('em_transito')}; "
            f"lead time {d.get('lead_time_dias')} dias; segurança {d.get('estoque_seguranca')} "
            f"({d.get('origem_estoque_seguranca') or 'não informado'}); pedido mínimo "
            f"{d.get('quantidade_minima_pedido')}; caixa com {d.get('multiplo_caixa')}."
        )
        linhas.append(f"- **Regra aplicada:** {r.get('regra', '')}")
        escolhido = r.get("fornecedor_escolhido") or "nenhum"
        prazo_pagamento = d.get("prazo_pagamento_dias") or 0
        pagamento = f"em {prazo_pagamento} dias" if prazo_pagamento else "à vista"
        linhas.append(
            f"- **Fornecedor escolhido:** {escolhido} "
            f"(custo total {_formatar_moeda(d.get('custo_total_unitario'))}/un, com impostos e frete; "
            f"pagamento {pagamento})."
        )
        if r.get("alerta_fornecedor"):
            linhas.append(f"- **Alerta:** {r['alerta_fornecedor']}")
        descartados = r.get("alternativas_descartadas") or []
        if descartados:
            linhas.append(
                "- **Alternativas descartadas:** "
                + "; ".join(f"{a['fornecedor']} ({a['motivo']})" for a in descartados)
                + "."
            )
        else:
            linhas.append("- **Alternativas descartadas:** nenhuma (fornecedor único cadastrado).")
    return linhas


def _construir_doc_compras(payload: dict) -> str:
    hoje = pd.Timestamp(payload["data_referencia"])
    skus = payload["skus"]
    criticos = [s for s in skus if s["urgencia"] == "Crítico"]
    a_comprar = [s for s in skus if s["quantidade_sugerida"] > 0]
    a_comprar.sort(key=lambda s: {"Crítico": 0, "Atenção": 1}.get(s["urgencia"], 2))
    custo_total = sum(s["custo_estimado_compra"] for s in a_comprar)

    linhas = [
        f"# Plano de Compras — {payload['data_referencia']}",
        "",
        "_Números calculados em Python. Este sistema apenas recomenda — nenhuma compra é feita automaticamente._",
        "",
        f"- SKUs em risco crítico de ruptura: **{len(criticos)}**",
        f"- Custo total estimado das compras sugeridas: **{_formatar_moeda(custo_total)}**",
        "",
    ]
    linhas.extend(_secao_saude_financeira(payload.get("financeiro", {})))
    linhas.extend(
        [
            "## Compras Sugeridas",
            "",
        ]
    )
    if a_comprar:
        linhas.append(
            "| SKU | Produto | Quantidade Sugerida | Fornecedor Recomendado "
            "| Custo Estimado | Urgência | Previsão (confiança) | Justificativa |"
        )
        linhas.append("|---|---|---|---|---|---|---|---|")
        for s in a_comprar:
            linhas.append(
                "| {sku} | {produto} | {qtd} | {fornecedor} | {custo} "
                "| {urgencia} | {previsao} | {justificativa} |".format(
                    sku=s["sku"],
                    produto=s["produto"],
                    qtd=s["quantidade_sugerida"],
                    fornecedor=s["fornecedor_recomendado"],
                    custo=_formatar_moeda(s["custo_estimado_compra"]),
                    urgencia=s["urgencia"],
                    previsao=_previsao_com_confianca(s),
                    justificativa=_justificativa(s, hoje),
                )
            )
    else:
        linhas.append("Nenhuma compra necessária no momento.")
    linhas.append("")

    baixa_confianca = [s for s in skus if s.get("confianca_previsao") == "baixa"]
    if baixa_confianca:
        linhas.append("## Previsão de Demanda — Atenção")
        linhas.append("")
        linhas.append(
            "_SKUs cuja previsão de demanda tem confiança baixa — a quantidade sugerida "
            "para eles merece uma revisão manual antes de confirmar a compra._"
        )
        linhas.append("")
        linhas.append("| SKU | Produto | Motivo |")
        linhas.append("|---|---|---|")
        for s in baixa_confianca:
            linhas.append(f"| {s['sku']} | {s['produto']} | {_motivo_confianca_baixa(s)} |")
        linhas.append("")

    adiados = [s for s in skus if s.get("dentro_do_orcamento") is False]
    if adiados:
        adiados.sort(key=lambda s: {"Crítico": 0, "Atenção": 1}.get(s["urgencia"], 2))
        linhas.append("## Adiado por Orçamento")
        linhas.append("")
        linhas.append(
            "_Esses SKUs precisam de reposição, mas ficaram de fora desta rodada pra caber no teto "
            "de orçamento que você definiu. A necessidade é real — fica registrada aqui pra não ser "
            "esquecida na próxima rodada de compras._"
        )
        linhas.append("")
        linhas.append("| SKU | Produto | Urgência | Quantidade Necessária | Custo Necessário |")
        linhas.append("|---|---|---|---|---|")
        for s in adiados:
            linhas.append(
                "| {sku} | {produto} | {urgencia} | {qtd} | {custo} |".format(
                    sku=s["sku"],
                    produto=s["produto"],
                    urgencia=s["urgencia"],
                    qtd=s.get("quantidade_necessaria_original"),
                    custo=_formatar_moeda(s.get("custo_necessario_original")),
                )
            )
        linhas.append("")

    linhas.append("## Pontos Críticos")
    linhas.append("")
    if criticos:
        for s in criticos:
            data_ruptura = s.get("data_estimada_ruptura") or "indeterminada (estoque já zerado)"
            linhas.append(
                f"- **{s['sku']} — {s['produto']}**: ruptura estimada em {data_ruptura}. {_justificativa(s, hoje)}"
            )
            if s.get("dentro_do_orcamento") is False:
                linhas.append(
                    "  - **Atenção**: mesmo sendo crítico, esse SKU foi adiado por causa do teto de "
                    "orçamento — avalie se vale abrir exceção."
                )
            if s.get("tem_multiplos_fornecedores") and s.get("comparativo_fornecedores"):
                partes = [
                    f"{f['fornecedor']} (custo {_formatar_moeda(f['custo_unitario'])}, "
                    f"lead time {f['lead_time_dias']}d)"
                    for f in s["comparativo_fornecedores"]
                ]
                linhas.append(f"  - Fornecedores disponíveis: {'; '.join(partes)}.")
    else:
        linhas.append("Nenhum SKU em risco crítico no momento.")

    em_excesso = [s for s in skus if s.get("urgencia") == "Excesso" and s.get("valor_em_excesso_reais")]
    if em_excesso:
        em_excesso.sort(key=lambda s: s.get("valor_em_excesso_reais", 0.0), reverse=True)
        linhas.append("")
        linhas.append("## Capital Parado (Excesso de Estoque)")
        linhas.append("")
        linhas.append(
            "_Itens sem giro recente, com estoque muito acima do normal — dinheiro parado que "
            "poderia estar em outro lugar._"
        )
        linhas.append("")
        linhas.append("| SKU | Produto | Estoque Atual | Capital Parado |")
        linhas.append("|---|---|---|---|")
        for s in em_excesso:
            linhas.append(
                f"| {s['sku']} | {s['produto']} | {s['estoque_atual']} | "
                f"{_formatar_moeda(s['valor_em_excesso_reais'])} |"
            )

    linhas.extend(_secao_alertas(skus))
    linhas.extend(_secao_rastreabilidade(a_comprar))

    linhas_rejeitadas = payload.get("linhas_rejeitadas") or []
    if linhas_rejeitadas:
        linhas.append("")
        linhas.append("## Linhas Rejeitadas na Importação")
        linhas.append("")
        linhas.append(
            "_Essas linhas tinham um dado inválido e foram ignoradas — as demais linhas da mesma "
            "planilha foram processadas normalmente._"
        )
        linhas.append("")
        linhas.append("| Planilha | Linha | Motivo |")
        linhas.append("|---|---|---|")
        for r in linhas_rejeitadas:
            linhas.append(f"| {r['planilha']} | {r['linha']} | {r['motivo']} |")

    return "\n".join(linhas)


def _resumo_curto(payload: dict) -> str:
    skus = payload["skus"]
    n_criticos = sum(1 for s in skus if s["urgencia"] == "Crítico")
    n_excesso = sum(1 for s in skus if s["urgencia"] == "Excesso")
    frase = (
        f"De {payload['total_skus_analisados']} SKUs, {n_criticos} estão em risco crítico de ruptura "
        f"e {n_excesso} têm excesso de estoque parado."
    )

    financeiro = payload.get("financeiro") or {}
    percentual = financeiro.get("percentual_faturamento_comprometido")
    if percentual is not None:
        rotulo = CLASSIFICACAO_SAUDE_COMPRA_LABELS.get(financeiro.get("classificacao_saude_compra"), "")
        frase += (
            f" O impacto mensal das compras sugeridas representa {percentual:.1f}% do faturamento projetado ({rotulo})."
        )
    return frase


ROTULOS_PERIODO_HISTORICO: dict[str, str] = {
    "ultimos_7_dias": "nos últimos 7 dias",
    "ultimos_30_dias": "nos últimos 30 dias",
    "ultimos_90_dias": "nos últimos 90 dias",
    "ultimos_180_dias": "nos últimos 180 dias",
    "ultimos_365_dias": "nos últimos 365 dias",
    "semana_atual": "nesta semana",
    "semana_anterior": "na semana passada",
    "mes_atual": "neste mês",
    "mes_anterior": "no mês passado",
    "trimestre_atual": "neste trimestre",
    "trimestre_anterior": "no trimestre passado",
    "semestre_atual": "neste semestre",
    "semestre_anterior": "no semestre passado",
    "ano_atual": "neste ano",
    "ano_anterior": "no ano passado",
}


def construir_resposta_historico(periodo_dados: dict) -> str:
    """Texto determinístico (Python, nunca a IA) com as métricas de um
    período consultado no histórico persistente (ver `historico.consultar_periodo`).
    Usado para responder perguntas como "faturamento do mês passado" com
    números reais — o modelo só identifica QUAL período consultar
    (`CONSULTAR_HISTORICO` no chat); é este texto que carrega os números.
    """
    rotulo = ROTULOS_PERIODO_HISTORICO.get(periodo_dados.get("periodo", ""), "no período consultado")
    inicio = periodo_dados.get("inicio", "?")
    fim = periodo_dados.get("fim", "?")

    if not periodo_dados.get("n_pedidos_total"):
        return f"Não encontrei nenhum pedido no histórico {rotulo} ({inicio} a {fim})."

    faturamento = _formatar_moeda(periodo_dados.get("faturamento_total"))
    unidades = periodo_dados.get("unidades_total") or 0
    n_validos = periodo_dados.get("n_pedidos_validos") or 0
    ticket_medio = periodo_dados.get("ticket_medio")
    taxa_cancelamento = periodo_dados.get("taxa_cancelamento_percentual")

    linhas = [f"**Histórico {rotulo}** ({inicio} a {fim}):"]
    linhas.append(f"- Faturamento: {faturamento}, em {n_validos} pedido(s) válido(s) e {unidades:.0f} unidade(s).")
    if ticket_medio is not None:
        linhas.append(f"- Ticket médio: {_formatar_moeda(ticket_medio)}.")
    if taxa_cancelamento is not None:
        linhas.append(f"- Taxa de cancelamento/devolução: {taxa_cancelamento:.1f}%.")

    por_canal = periodo_dados.get("por_canal") or {}
    if por_canal:
        partes_canal = [f"{canal}: {_formatar_moeda(dados.get('faturamento'))}" for canal, dados in por_canal.items()]
        linhas.append(f"- Por canal: {', '.join(partes_canal)}.")

    return "\n".join(linhas)


def _construir_documentos(payload: dict) -> dict[str, str]:
    """Monta os 3 documentos inteiramente em Python a partir do payload já
    calculado — usado tanto no modo mock quanto no modo com IA real. A IA
    nunca escreve tabelas nem transcreve números: isso elimina o maior custo
    de tempo/tokens da geração (reescrever uma linha por SKU) e qualquer
    risco de erro de transcrição, já que o texto sai direto dos mesmos
    números de `analysis.py`."""
    return {
        "analise_vendas.md": _construir_doc_vendas(payload),
        "analise_estoque.md": _construir_doc_estoque(payload),
        "plano_de_compras.md": _construir_doc_compras(payload),
    }
