"""
Cálculos de compras por SKU.

*** IMPORTANTE ***
TODOS os cálculos numéricos deste sistema (velocidade de venda, cobertura de
estoque, ponto de pedido, quantidade sugerida de compra, margem por
fornecedor) acontecem exclusivamente aqui, em código Python determinístico
com pandas. Nada disso é delegado a um modelo de linguagem.

O papel da IA, implementado em `ai_report.py`, é *ler os números já prontos*
e apenas priorizar, justificar e redigir o relatório em linguagem natural —
a IA nunca refaz, arredonda ou "corrige" nenhuma conta feita aqui. Isso é
reforçado explicitamente no prompt enviado ao modelo.

Este módulo não lê arquivos nem chama APIs externas: recebe os DataFrames já
validados por `ingest.py` e devolve DataFrames/estruturas com os resultados.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from forecast import VERSAO_METODO_PREVISAO, ResultadoPrevisao, prever_demanda

JANELAS_DIAS = (7, 14, 30)
CANAIS = {"Mercado Livre": "ml", "Shopee": "shopee"}

# Peso dado a cada janela ao compor a "velocidade de referência" usada nas
# demais contas (ponto de pedido, quantidade sugerida etc.). Dá mais peso ao
# curto prazo, mas sem ignorar a tendência de 30 dias.
PESOS_VELOCIDADE_REFERENCIA = {7: 0.5, 14: 0.3, 30: 0.2}

HORIZONTE_COBERTURA_ALVO_DIAS = 30  # até quantos dias de estoque a compra sugerida deve cobrir
LIMIAR_EXCESSO_DIAS = 60  # cobertura acima disso é considerada estoque parado

# Estoque de segurança calculado (Fase 1, item 5): portado de
# alfred-saas/alfred/engine/formulas.py, em float em vez de Decimal — este
# módulo já é float/pandas do início ao fim, então usar Decimal só aqui
# criaria conversões de ida e volta sem ganho real de precisão (estoque de
# segurança é sempre arredondado para um número inteiro de unidades).
#
# Duas fórmulas coexistem pela mesma razão documentada em alfred-saas/
# CLAUDE.md: a estatística (regra, por classe ABC) precisa de histórico
# suficiente para um desvio-padrão confiável; a de pico de demanda é o
# fallback para SKU com pouco histórico de venda.
Z_POR_CLASSE_ABC: dict[str, float] = {"A": 1.645, "B": 1.282, "C": 1.036}
LIMIAR_DIAS_HISTORICO_PARA_METODO_ESTATISTICO = 30
JANELA_DIAS_DEMANDA_DIARIA = 90  # histórico usado para desvio-padrão/pico de demanda diária


# Métodos de demanda aceitos por `analisar_skus` (Fase 2): "previsao" (padrão,
# src/forecast.py) ou "media_movel" (a velocidade ponderada 7/14/30 da Fase
# 1 — mantida como baseline de comparação no backtest e como fallback se a
# previsão falhar).
METODOS_DEMANDA = ("previsao", "media_movel")
# Estoque de segurança pela variabilidade MEDIDA do erro de previsão
# (z × σ_erro_diário × √lead time) só quando o erro foi medido em pelo
# menos este número de dias; senão, os métodos da Fase 1.
MINIMO_DIAS_ERRO_PARA_ESTOQUE_SEGURANCA = 14


def escolher_metodo_estoque_seguranca(dias_de_historico: int) -> str:
    """Decide qual método de estoque de segurança usar para um SKU: "estatistico"
    (regra) ou "fallback_pico_demanda" (SKU com menos de
    `LIMIAR_DIAS_HISTORICO_PARA_METODO_ESTATISTICO` dias de histórico de venda —
    desvio-padrão não é confiável com tão pouco dado). Quem chama esta função
    sempre sinaliza em `avisos` quando o retorno for o fallback (nunca é uma
    troca silenciosa) — ver `estoque_minimo_origem` no resultado de `analisar_skus`."""
    if dias_de_historico < LIMIAR_DIAS_HISTORICO_PARA_METODO_ESTATISTICO:
        return "fallback_pico_demanda"
    return "estatistico"


def calcular_estoque_seguranca_estatistico(
    desvio_padrao_demanda_diaria: float, lead_time_dias: float, classe_abc: str
) -> float:
    """Estoque de segurança = z × desvio-padrão da demanda diária × √lead time,
    com z pelo nível de serviço da classe ABC do SKU (A=95%, B=90%, C=85%)."""
    z = Z_POR_CLASSE_ABC[classe_abc]
    bruto = z * desvio_padrao_demanda_diaria * math.sqrt(max(lead_time_dias, 0.0))
    return max(bruto, 0.0)


def calcular_estoque_seguranca_fallback_pico_demanda(
    pico_demanda_diaria: float,
    lead_time_maximo_dias: float,
    demanda_diaria_planejada: float,
    lead_time_dias: float,
) -> float:
    """Pior caso de demanda no maior lead time já visto do fornecedor, menos o
    consumo esperado no lead time normal — usado só quando não há histórico
    suficiente para o método estatístico (ver `escolher_metodo_estoque_seguranca`)."""
    bruto = pico_demanda_diaria * lead_time_maximo_dias - demanda_diaria_planejada * lead_time_dias
    return max(bruto, 0.0)


def _serie_diaria_demanda(
    vendas_sku: pd.DataFrame, hoje: pd.Timestamp, janela_dias: int = JANELA_DIAS_DEMANDA_DIARIA
) -> pd.Series:
    """Demanda diária (soma de `quantidade`) do SKU nos últimos `janela_dias`
    antes de `hoje`, com um dia por índice, preenchendo com 0 qualquer dia
    sem nenhuma venda (nunca omitindo-o) — omitir dias sem venda sub-estimaria
    tanto o desvio-padrão quanto o pico real de demanda."""
    corte_inicio = (hoje - pd.Timedelta(days=janela_dias)).normalize()
    fim = hoje.normalize()
    sub = vendas_sku[(vendas_sku["data"] >= corte_inicio) & (vendas_sku["data"] < fim)]
    por_dia = sub.groupby(sub["data"].dt.normalize())["quantidade"].sum()
    indice_completo = pd.date_range(corte_inicio, fim - pd.Timedelta(days=1), freq="D")
    if len(indice_completo) == 0:
        return pd.Series(dtype="float64")
    return por_dia.reindex(indice_completo, fill_value=0).astype("float64")


def calcular_desvio_padrao_demanda_diaria(
    vendas_sku: pd.DataFrame, hoje: pd.Timestamp, janela_dias: int = JANELA_DIAS_DEMANDA_DIARIA
) -> float:
    """Desvio-padrão (amostral) da demanda diária do SKU na janela recente.
    Usado pelo método estatístico de estoque de segurança."""
    serie = _serie_diaria_demanda(vendas_sku, hoje, janela_dias)
    if len(serie) < 2:
        return 0.0
    desvio = serie.std(ddof=1)
    return float(desvio) if pd.notna(desvio) else 0.0


def calcular_pico_demanda_diaria(
    vendas_sku: pd.DataFrame, hoje: pd.Timestamp, janela_dias: int = JANELA_DIAS_DEMANDA_DIARIA
) -> float:
    """Maior demanda num único dia do SKU na janela recente. Usado pelo
    método de fallback (pico de demanda) de estoque de segurança."""
    serie = _serie_diaria_demanda(vendas_sku, hoje, janela_dias)
    if serie.empty:
        return 0.0
    return float(serie.max())


def _demanda_diaria_estatisticas_por_sku(
    vendas: pd.DataFrame, hoje: pd.Timestamp, janela_dias: int = JANELA_DIAS_DEMANDA_DIARIA
) -> tuple[pd.Series, pd.Series]:
    """Equivalente a chamar `calcular_desvio_padrao_demanda_diaria` e
    `calcular_pico_demanda_diaria` para cada SKU, mas calculando TODOS os
    SKUs de uma vez (um único groupby + pivot sobre `vendas` inteiro) em vez
    de um `groupby` por SKU dentro de um loop de milhares de iterações — o
    custo fixo de `groupby`/`date_range` por chamada do pandas é que dominava
    o tempo (mesmo padrão já corrigido em `calcular_velocidade_vendas` e
    `escolher_fornecedor_recomendado`; sem isso, o estoque de segurança
    calculado para SKUs sem `estoque_minimo` informado levava ~13s para
    3.000 SKUs, acima da meta de desempenho da Fase 1).

    Retorna (desvio_padrao_por_sku, pico_por_sku), ambas `pd.Series`
    indexadas por sku; um SKU sem nenhuma venda na janela simplesmente não
    aparece em nenhuma das duas (quem chama usa 0.0 como padrão)."""
    corte_inicio = (hoje - pd.Timedelta(days=janela_dias)).normalize()
    fim = hoje.normalize()
    sub = vendas[(vendas["data"] >= corte_inicio) & (vendas["data"] < fim)]
    indice_completo = pd.date_range(corte_inicio, fim - pd.Timedelta(days=1), freq="D")

    if sub.empty or len(indice_completo) < 2:
        vazio = pd.Series(dtype="float64")
        return vazio, vazio

    tabela = (
        sub.groupby([sub["sku"], sub["data"].dt.normalize()])["quantidade"]
        .sum()
        .unstack(fill_value=0)
        .reindex(columns=indice_completo, fill_value=0)
    )
    return tabela.std(axis=1, ddof=1), tabela.max(axis=1)


def calcular_classe_abc(vendas: pd.DataFrame) -> pd.Series:
    """Classificação ABC **simplificada** por faturamento no período —
    aproximação documentada, não uma curva ABC de verdade por margem/
    estratégia de negócio (gap conhecido, sem curva ABC própria no sistema
    ainda; ver alfred-saas/CLAUDE.md, "Fornecedor canônico ainda não
    modelado"). Critério: SKUs ordenados por faturamento no período,
    decrescente; os 20% primeiros (por contagem de SKU) = classe A, os 30%
    seguintes = classe B, os 50% restantes = classe C.

    Usada só para escolher o nível de serviço (z) do estoque de segurança
    estatístico — nunca para nenhuma outra decisão de negócio. SKU sem
    nenhum faturamento positivo no período não aparece no resultado; quem
    chama usa "C" (menor z) como padrão nesse caso.
    """
    if vendas.empty:
        return pd.Series(dtype="string")

    faturamento_por_sku = (vendas["quantidade"] * vendas["preco_unitario"]).groupby(vendas["sku"]).sum()
    faturamento_por_sku = faturamento_por_sku[faturamento_por_sku > 0].sort_values(ascending=False)

    n = len(faturamento_por_sku)
    if n == 0:
        return pd.Series(dtype="string")

    corte_a = math.ceil(n * 0.20)
    corte_b = math.ceil(n * 0.50)
    classes = pd.Series("C", index=faturamento_por_sku.index, dtype="string")
    classes.iloc[:corte_a] = "A"
    classes.iloc[corte_a:corte_b] = "B"
    return classes


def calcular_velocidade_vendas(vendas: pd.DataFrame, hoje: pd.Timestamp) -> pd.DataFrame:
    """Velocidade de venda (unidades/dia) por SKU, em médias móveis de 7/14/30 dias,
    total e por canal. SKUs sem nenhuma venda no período aparecem com velocidade 0.0
    (não com NaN), pois "sem vendas recentes" é um resultado válido, não um erro.
    """
    # Vetorizado por janela (3 passagens sobre `vendas` inteiro, cada uma
    # seguida de um `groupby("sku").sum()`), em vez de um filtro por SKU
    # repetido 3.000+ vezes sobre as até 45.000 linhas de `vendas` — era o
    # maior gargalo restante depois de corrigir os filtros equivalentes em
    # `analisar_skus` (ver teste de performance com 3.000 SKUs/45.000 vendas).
    skus = sorted(vendas["sku"].unique())
    df = pd.DataFrame(index=pd.Index(skus, name="sku"))
    for janela in JANELAS_DIAS:
        df[f"velocidade_{janela}d_total"] = 0.0
        for canal_sufixo in CANAIS.values():
            df[f"velocidade_{janela}d_{canal_sufixo}"] = 0.0

    for janela in JANELAS_DIAS:
        corte_inicio = hoje - pd.Timedelta(days=janela)
        sub = vendas[(vendas["data"] >= corte_inicio) & (vendas["data"] < hoje)]

        total_por_sku = sub.groupby("sku")["quantidade"].sum() / janela
        df[f"velocidade_{janela}d_total"] = df.index.map(total_por_sku).fillna(0.0)

        for canal_nome, canal_sufixo in CANAIS.items():
            qtd_por_sku = sub.loc[sub["canal"] == canal_nome].groupby("sku")["quantidade"].sum() / janela
            df[f"velocidade_{janela}d_{canal_sufixo}"] = df.index.map(qtd_por_sku).fillna(0.0)

    pesos_soma = sum(PESOS_VELOCIDADE_REFERENCIA.values())
    df["velocidade_referencia"] = sum(
        df[f"velocidade_{janela}d_total"] * peso
        for janela, peso in PESOS_VELOCIDADE_REFERENCIA.items()
    ) / pesos_soma

    return df


def calcular_cobertura(estoque_atual: int, velocidade_referencia: float) -> float | None:
    """Cobertura de estoque em dias. Retorna None quando não há velocidade de venda
    (não dá para estimar quantos dias um estoque "dura" se não há consumo)."""
    if velocidade_referencia <= 0:
        return None
    return estoque_atual / velocidade_referencia


# Acima disso a "data de ruptura" não tem significado prático (e, com uma
# previsão de demanda muito baixa, ex. 0,001/dia, estouraria o limite de
# datas do pandas, ano 2262): o SKU sai sem data estimada de ruptura.
LIMITE_DIAS_DATA_RUPTURA = 3650


def calcular_data_ruptura(hoje: pd.Timestamp, cobertura_dias: float | None) -> pd.Timestamp | None:
    """Data estimada em que o estoque chega a zero, assumindo velocidade constante."""
    if cobertura_dias is None or cobertura_dias > LIMITE_DIAS_DATA_RUPTURA:
        return None
    return hoje + pd.Timedelta(days=cobertura_dias)


def escolher_fornecedor_recomendado(fornecedores_sku: pd.DataFrame) -> pd.Series:
    """Escolhe o fornecedor recomendado para um SKU entre os ativos: menor custo
    unitário primeiro, com o menor lead time como critério de desempate."""
    # Atalho para o caso comum (SKU com um único fornecedor cadastrado):
    # `sort_values`/filtro booleano têm um custo fixo por chamada que pandas
    # paga independente do tamanho do DataFrame — chamado 1x por SKU
    # (milhares de vezes em produção), esse custo fixo é o que dominava o
    # tempo total, não o tamanho de `fornecedores_sku` em si.
    if len(fornecedores_sku) == 1:
        return fornecedores_sku.iloc[0]

    ativos = fornecedores_sku[fornecedores_sku["ativo"]]
    if ativos.empty:
        ativos = fornecedores_sku  # fallback: nenhum ativo, considera todos
    escolhido = ativos.sort_values(["custo_unitario", "lead_time_dias"]).iloc[0]
    return escolhido


def calcular_ponto_pedido(velocidade_referencia: float, lead_time_dias: int, estoque_seguranca: int) -> float:
    """Ponto de pedido = consumo esperado durante o lead time do fornecedor + estoque
    de segurança. Quando o estoque disponível cai até esse nível, é hora de comprar."""
    return velocidade_referencia * lead_time_dias + estoque_seguranca


def calcular_quantidade_sugerida(
    estoque_atual: int,
    velocidade_referencia: float,
    ponto_pedido: float,
    estoque_seguranca: int,
    quantidade_minima_pedido: int,
    lead_time_dias: int = 0,
    horizonte_cobertura_alvo_dias: int = HORIZONTE_COBERTURA_ALVO_DIAS,
) -> int:
    """Quantidade sugerida de compra, respeitando a quantidade mínima de pedido (MOQ)
    do fornecedor. Só sugere compra quando o estoque está no ponto de pedido ou abaixo
    dele; caso contrário a quantidade sugerida é 0 (nenhuma ação necessária agora).

    O horizonte de reposição usado é sempre pelo menos `lead_time_dias`: quando o
    lead time do fornecedor é maior que `horizonte_cobertura_alvo_dias` (30), usar
    só os 30 dias padrão podia zerar `necessidade_bruta` mesmo com
    `estoque_atual <= ponto_pedido` (que já usa `lead_time_dias` na sua fórmula) —
    ou seja, um SKU classificado "Atenção"/"Crítico" (abaixo do ponto de pedido)
    podia sair com quantidade sugerida 0 e sumir da lista de compras, sem nenhuma
    explicação. Usando `max(horizonte_cobertura_alvo_dias, lead_time_dias)`, sempre
    que `estoque_atual <= ponto_pedido` a quantidade sugerida é garantidamente > 0.
    """
    if estoque_atual > ponto_pedido:
        return 0

    horizonte_efetivo = max(horizonte_cobertura_alvo_dias, lead_time_dias)
    necessidade_bruta = velocidade_referencia * horizonte_efetivo + estoque_seguranca - estoque_atual
    necessidade_bruta = max(necessidade_bruta, 0.0)

    if necessidade_bruta <= 0:
        return 0

    quantidade = max(necessidade_bruta, quantidade_minima_pedido)
    return math.ceil(quantidade)


def classificar_urgencia(
    estoque_atual: int,
    velocidade_referencia: float,
    cobertura_dias: float | None,
    lead_time_dias: int,
    ponto_pedido: float,
) -> str:
    """Classifica a urgência de ação para o SKU:
    - "Crítico": estoque zerado com demanda ativa, ou cobertura menor que o lead
      time do fornecedor (o pedido não chega a tempo de evitar ruptura).
    - "Atenção": estoque já no ponto de pedido ou abaixo, mas ainda há cobertura
      maior que o lead time (dá tempo de agir sem ruptura iminente).
    - "Excesso": sem risco de ruptura e cobertura muito acima do normal (estoque
      parado) ou item sem nenhuma venda recente mas com estoque em mãos.
    - "Sem Giro": sem vendas recentes e sem estoque relevante — não há ação de
      compra a fazer nem excesso a resolver.
    - "OK": nenhuma das situações acima; estoque saudável.
    """
    if estoque_atual <= 0:
        return "Crítico" if velocidade_referencia > 0 else "Sem Giro"

    if velocidade_referencia == 0:
        return "Excesso" if estoque_atual > 0 else "Sem Giro"

    if cobertura_dias is not None and cobertura_dias <= lead_time_dias:
        return "Crítico"
    if estoque_atual <= ponto_pedido:
        return "Atenção"
    if cobertura_dias is not None and cobertura_dias > LIMIAR_EXCESSO_DIAS:
        return "Excesso"
    return "OK"


def calcular_preco_venda_medio(vendas_sku: pd.DataFrame) -> float | None:
    """Preço médio de venda (ponderado pela quantidade) do SKU em todo o histórico
    disponível. Usado como referência para estimar margem por fornecedor.

    Recebe o DataFrame já filtrado para o SKU (ver `analisar_skus`, que faz
    esse filtro uma única vez por SKU usando um dict pré-agrupado por
    `vendas.groupby("sku")`, em vez de cada chamada aqui refiltrar as
    vendas inteiras — eram 3.000 filtros O(n) sobre até 45.000 linhas,
    o maior gargalo de desempenho medido em `analisar_skus`)."""
    if vendas_sku.empty or vendas_sku["quantidade"].sum() == 0:
        return None
    receita = (vendas_sku["quantidade"] * vendas_sku["preco_unitario"]).sum()
    return receita / vendas_sku["quantidade"].sum()


def calcular_mensalizacao_compra(
    quantidade_sugerida: int,
    velocidade_referencia: float,
    custo_estimado_compra: float,
    horizonte_dias: int = HORIZONTE_COBERTURA_ALVO_DIAS,
) -> tuple[float | None, float]:
    """Quando a quantidade mínima de pedido (MOQ) de um fornecedor obriga a
    comprar muito mais do que o necessário para `horizonte_dias`, a compra
    resultante dura bem mais que esse horizonte — às vezes muitos meses.
    Cobrar o custo TOTAL dessa compra contra apenas `horizonte_dias` de
    faturamento é enganoso (parece "impagável" mesmo quando é, na verdade,
    um investimento pontual que se paga ao longo de vários meses).

    Retorna (dias_de_cobertura_que_a_compra_fornece, custo_mensalizado): o
    custo já dividido proporcionalmente pelo tempo real que a compra vai
    durar, para comparação justa com o faturamento de um único horizonte.
    Sem velocidade de venda não há como estimar duração — usa-se o custo
    cheio (mais conservador) nesse caso.
    """
    if velocidade_referencia <= 0 or quantidade_sugerida <= 0:
        return None, custo_estimado_compra

    dias_cobertura_compra = quantidade_sugerida / velocidade_referencia
    if dias_cobertura_compra <= 0:
        return dias_cobertura_compra, custo_estimado_compra

    fator_mensalizacao = min(1.0, horizonte_dias / dias_cobertura_compra)
    return dias_cobertura_compra, custo_estimado_compra * fator_mensalizacao


def classificar_saude_compra(percentual_faturamento_comprometido: float | None) -> str:
    if percentual_faturamento_comprometido is None:
        return "sem_referencia"
    if percentual_faturamento_comprometido <= 50:
        return "saudavel"
    if percentual_faturamento_comprometido <= 100:
        return "atencao"
    return "critico"


def calcular_indicadores_financeiros(
    vendas: pd.DataFrame,
    resumo: pd.DataFrame,
    horizonte_dias: int = HORIZONTE_COBERTURA_ALVO_DIAS,
) -> dict:
    """Compara o faturamento da empresa com o custo total das compras sugeridas,
    para que uma sugestão de compra nunca apareça sem contexto financeiro.

    O faturamento total do período em `vendas.csv` não é comparável direto com
    o custo de uma compra pensada para cobrir `horizonte_dias` (normalmente 30)
    — por isso a comparação correta é contra o faturamento MÉDIO DIÁRIO do
    período projetado para esse mesmo horizonte (regra de três simples, não
    uma estimativa "inventada": é o mesmo tipo de extrapolação de ritmo atual
    já usado em `velocidade_referencia`). Isso é sempre rotulado como projeção,
    nunca apresentado como se fosse um valor já realizado.
    """
    if vendas.empty:
        dias_periodo = 0
        faturamento_total_periodo = 0.0
    else:
        faturamento_total_periodo = float((vendas["quantidade"] * vendas["preco_unitario"]).sum())
        dias_periodo = int((vendas["data"].max() - vendas["data"].min()).days) + 1

    faturamento_diario_medio = faturamento_total_periodo / dias_periodo if dias_periodo > 0 else 0.0
    faturamento_projetado_horizonte = faturamento_diario_medio * horizonte_dias

    a_comprar = resumo.loc[resumo["quantidade_sugerida"] > 0]
    # Desembolso imediato: quanto sai do caixa agora para fechar todos os pedidos
    # sugeridos, à vista — não depende de quanto tempo o estoque comprado dura.
    custo_total_compras_sugeridas = float(a_comprar["custo_estimado_compra"].sum())
    # Impacto mensal equivalente: o mesmo desembolso, mas com compras que duram
    # mais que `horizonte_dias` (comum quando o pedido mínimo do fornecedor
    # obriga a comprar muito mais do que o necessário) contabilizadas apenas
    # pela fração proporcional a esse horizonte — ver calcular_mensalizacao_compra.
    # É essa versão que se compara de forma justa ao faturamento projetado.
    if "custo_mensalizado_compra" in a_comprar.columns:
        custo_mensalizado_compras_sugeridas = float(a_comprar["custo_mensalizado_compra"].sum())
    else:
        custo_mensalizado_compras_sugeridas = custo_total_compras_sugeridas

    saldo_projetado_apos_compras = faturamento_projetado_horizonte - custo_mensalizado_compras_sugeridas

    if faturamento_projetado_horizonte > 0:
        percentual_faturamento_comprometido = (
            custo_mensalizado_compras_sugeridas / faturamento_projetado_horizonte * 100
        )
    else:
        percentual_faturamento_comprometido = None

    classificacao_saude_compra = classificar_saude_compra(percentual_faturamento_comprometido)

    # Capital imobilizado (Fase 1, item 6): dinheiro já parado em estoque
    # HOJE, independente de qualquer compra sugerida — não é projeção, é o
    # estoque atual x custo unitário, somado por SKU (ver `analisar_skus`).
    capital_total_imobilizado_reais = (
        float(resumo["valor_em_estoque_reais"].sum()) if "valor_em_estoque_reais" in resumo.columns else 0.0
    )
    capital_em_excesso_reais = (
        float(resumo["valor_em_excesso_reais"].sum()) if "valor_em_excesso_reais" in resumo.columns else 0.0
    )

    return {
        "dias_periodo_analisado": dias_periodo,
        "faturamento_total_periodo": faturamento_total_periodo,
        "faturamento_diario_medio": faturamento_diario_medio,
        "horizonte_projecao_dias": horizonte_dias,
        "faturamento_projetado_horizonte": faturamento_projetado_horizonte,
        "custo_total_compras_sugeridas": custo_total_compras_sugeridas,
        "custo_mensalizado_compras_sugeridas": custo_mensalizado_compras_sugeridas,
        "saldo_projetado_apos_compras": saldo_projetado_apos_compras,
        "percentual_faturamento_comprometido": percentual_faturamento_comprometido,
        "classificacao_saude_compra": classificacao_saude_compra,
        "capital_total_imobilizado_reais": capital_total_imobilizado_reais,
        "capital_em_excesso_reais": capital_em_excesso_reais,
    }


def comparar_fornecedores(fornecedores_sku: pd.DataFrame, preco_venda_medio: float | None) -> pd.DataFrame:
    """Tabela comparativa de margem por fornecedor de um SKU. Só é relevante quando
    o SKU tem mais de um fornecedor cadastrado (permite decidir qual usar)."""
    tabela = fornecedores_sku[
        ["fornecedor", "lead_time_dias", "quantidade_minima_pedido", "custo_unitario", "ativo"]
    ].copy()
    if preco_venda_medio is None:
        tabela["margem_estimada"] = None
        tabela["margem_percentual"] = None
    else:
        tabela["margem_estimada"] = preco_venda_medio - tabela["custo_unitario"]
        tabela["margem_percentual"] = tabela["margem_estimada"] / preco_venda_medio
    return tabela.sort_values("custo_unitario").reset_index(drop=True)


@dataclass
class ResultadoAnalise:
    """Resultado completo da análise: uma linha resumo por SKU, a tabela
    comparativa de margem para SKUs com mais de um fornecedor, e os
    indicadores financeiros (faturamento x custo das compras sugeridas)."""

    resumo: pd.DataFrame
    comparativo_fornecedores: dict[str, pd.DataFrame] = field(default_factory=dict)
    financeiro: dict = field(default_factory=dict)
    # Fase 2: método de demanda efetivamente usado, a previsão completa
    # (None no método "media_movel" ou quando a previsão falhou) e avisos
    # sobre a previsão (ex.: fallback para média móvel).
    metodo_demanda: str = "media_movel"
    versao_metodo_previsao: str | None = None
    previsao: ResultadoPrevisao | None = None
    premissas_previsao: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)


# Colunas de `resumo`, na ordem em que são montadas em `analisar_skus` —
# passadas explicitamente ao construir o DataFrame para que um `estoque`
# vazio (ex.: loja nova, ainda sem nenhum SKU cadastrado) produza um
# `resumo` vazio mas com as colunas certas, em vez de um DataFrame sem
# nenhuma coluna (que quebraria tanto a ordenação por urgência abaixo
# quanto `calcular_indicadores_financeiros`).
COLUNAS_RESUMO_SKU = [
    "sku",
    "produto",
    "estoque_atual",
    "estoque_minimo",
    "estoque_minimo_origem",
    "velocidade_7d_total",
    "velocidade_14d_total",
    "velocidade_30d_total",
    "velocidade_referencia",
    # Fase 2: de onde veio `velocidade_referencia` ("previsao" ou
    # "media_movel") e a média móvel ponderada sempre calculada, como
    # baseline de comparação.
    "fonte_velocidade",
    "velocidade_media_movel",
    "demanda_prevista_lead_time",
    "previsao_periodo_dias",
    "previsao_periodo",
    "previsao_pessimista",
    "previsao_otimista",
    "confianca_previsao",
    "metodo_previsao",
    "sigma_erro_diario",
    "justificativa_previsao",
    "fatores_aplicados",
    "avisos_previsao",
    "categoria",
    "cobertura_dias",
    "data_estimada_ruptura",
    "fornecedor_recomendado",
    "lead_time_dias",
    "custo_unitario",
    "quantidade_minima_pedido",
    "ponto_pedido",
    "quantidade_sugerida",
    "custo_estimado_compra",
    "dias_cobertura_compra_sugerida",
    "custo_mensalizado_compra",
    "urgencia",
    "preco_venda_medio",
    "margem_estimada",
    "margem_percentual",
    "n_fornecedores",
    "tem_multiplos_fornecedores",
    "valor_em_estoque_reais",
    "valor_em_excesso_reais",
]


def analisar_skus(
    vendas: pd.DataFrame,
    estoque: pd.DataFrame,
    fornecedores: pd.DataFrame,
    hoje: pd.Timestamp | None = None,
    metodo: str = "previsao",
    promocoes_planejadas: pd.DataFrame | None = None,
    calendario: list | None = None,
) -> ResultadoAnalise:
    """Executa a análise completa por SKU. Todas as contas são feitas aqui; nenhuma
    chamada de rede ou de IA acontece neste módulo.

    `metodo` (Fase 2): "previsao" (padrão) usa a demanda PREVISTA de
    src/forecast.py — soma dia a dia no lead time (ponto de pedido), no
    horizonte de reposição (quantidade sugerida) e acumulada até consumir o
    estoque (cobertura) —, com estoque de segurança pelo erro medido da
    previsão. "media_movel" reproduz a Fase 1 (velocidade ponderada
    7/14/30). Se a previsão falhar, cai para a média móvel com aviso.
    `promocoes_planejadas`/`calendario`: repassados a `prever_demanda`."""
    if metodo not in METODOS_DEMANDA:
        raise ValueError(f"metodo deve ser um de {METODOS_DEMANDA}, não {metodo!r}")
    if hoje is None:
        hoje = (vendas["data"].max() + pd.Timedelta(days=1)) if not vendas.empty else pd.Timestamp.today().normalize()

    velocidades = calcular_velocidade_vendas(vendas, hoje)

    # Pré-agrupar fornecedores e vendas por SKU uma única vez, em vez de
    # refiltrar o DataFrame inteiro a cada SKU dentro do loop abaixo —
    # isso trocava um custo O(n_skus × n_fornecedores + n_skus × n_vendas)
    # por O(n_fornecedores + n_vendas), essencial para rodar em segundos
    # com milhares de SKUs e dezenas de milhares de linhas de venda.
    fornecedores_por_sku = {sku: grupo for sku, grupo in fornecedores.groupby("sku")}
    vendas_por_sku = {sku: grupo for sku, grupo in vendas.groupby("sku")}
    vendas_vazio = vendas.iloc[0:0]

    # Pré-calculado uma vez para todo o lote (nunca por SKU, mesmo motivo de
    # desempenho acima): dias de histórico de venda por SKU, para decidir o
    # método de estoque de segurança (ver `escolher_metodo_estoque_seguranca`),
    # e a classificação ABC simplificada, para o nível de serviço do método
    # estatístico (ver `calcular_classe_abc`).
    if not vendas.empty:
        dias_historico_por_sku = ((hoje - vendas.groupby("sku")["data"].min()).dt.days).to_dict()
    else:
        dias_historico_por_sku = {}
    classes_abc_por_sku = calcular_classe_abc(vendas).to_dict()
    desvio_padrao_por_sku, pico_demanda_por_sku = _demanda_diaria_estatisticas_por_sku(vendas, hoje)

    # Fornecedor recomendado (e portanto lead time) antes do laço principal:
    # a previsão precisa saber, para cada SKU, quantos dias somar.
    fornecedores_escolhidos = []
    for sku in estoque["sku"]:
        fornecedores_sku = fornecedores_por_sku.get(sku)
        if fornecedores_sku is None or fornecedores_sku.empty:
            raise ValueError(f"SKU {sku} não possui fornecedor cadastrado.")
        fornecedores_escolhidos.append(escolher_fornecedor_recomendado(fornecedores_sku))
    lead_times = np.array([int(f["lead_time_dias"]) for f in fornecedores_escolhidos], dtype=float)
    horizontes_reposicao = np.maximum(lead_times, HORIZONTE_COBERTURA_ALVO_DIAS)

    avisos: list[str] = []
    previsao: ResultadoPrevisao | None = None
    if metodo == "previsao" and len(estoque):
        try:
            categorias = (
                dict(zip(estoque["sku"], estoque["categoria"])) if "categoria" in estoque.columns else None
            )
            horizonte = int(min((lead_times + horizontes_reposicao).max(), 400)) + 1
            previsao = prever_demanda(
                vendas,
                hoje,
                skus=list(estoque["sku"]),
                horizonte_dias=horizonte,
                estoque_atual=dict(zip(estoque["sku"], estoque["estoque_atual"].astype(float))),
                categorias=categorias,
                calendario=calendario,
                promocoes_planejadas=promocoes_planejadas,
            )
        except Exception as exc:  # noqa: BLE001 — qualquer falha da previsão cai no fallback, nunca derruba a análise
            avisos.append(
                "A previsão de demanda falhou e a análise usou a média móvel 7/14/30 como "
                f"fallback para todos os SKUs (erro: {type(exc).__name__}: {exc})."
            )
            previsao = None

    if previsao is not None:
        demanda_lead_time = previsao.soma(lead_times)
        demanda_reposicao = previsao.soma(horizontes_reposicao)
        cobertura_prevista = previsao.dias_ate_consumir(estoque["estoque_atual"].to_numpy(dtype=float))
        resumo_previsao = previsao.resumo(horizontes_reposicao).to_dict("records")
        sigma_lead_time_por_posicao = previsao.sigma_horizonte(lead_times)
        detalhes_previsao = previsao.detalhes.to_dict("records")

    linhas = []
    comparativos: dict[str, pd.DataFrame] = {}

    for posicao, item_estoque in enumerate(estoque.itertuples(index=False)):
        sku = item_estoque.sku
        fornecedores_sku = fornecedores_por_sku[sku]

        vel_row = velocidades.loc[sku] if sku in velocidades.index else pd.Series(
            {f"velocidade_{j}d_total": 0.0 for j in JANELAS_DIAS} | {"velocidade_referencia": 0.0}
        )
        velocidade_media_movel = float(vel_row["velocidade_referencia"])

        estoque_atual = int(item_estoque.estoque_atual)

        fornecedor_recomendado = fornecedores_escolhidos[posicao]
        lead_time_dias = int(fornecedor_recomendado["lead_time_dias"])
        horizonte_reposicao = int(horizontes_reposicao[posicao])

        if previsao is not None:
            # Velocidades "equivalentes": a média diária prevista em cada
            # janela, de forma que as fórmulas da Fase 1 (velocidade × dias)
            # reproduzam exatamente a soma dia a dia da previsão.
            fonte_velocidade = "previsao"
            velocidade_lead_time = float(demanda_lead_time[posicao]) / lead_time_dias if lead_time_dias else 0.0
            velocidade_referencia = float(demanda_reposicao[posicao]) / horizonte_reposicao
            info_previsao = resumo_previsao[posicao]
            detalhe = detalhes_previsao[posicao]
        else:
            fonte_velocidade = "media_movel"
            velocidade_lead_time = velocidade_referencia = velocidade_media_movel
            info_previsao = None
            detalhe = None

        # Estoque de segurança: um valor manual informado pelo usuário em
        # estoque.csv (mesmo quando esse valor é 0 — uma decisão legítima de
        # "não quero buffer neste SKU") é sempre o override final, nunca
        # sobrescrito. Só quando a coluna está genuinamente ausente (pd.NA,
        # ver ingest.DEFAULTS_ESTOQUE) o Alfred calcula um valor — estatístico
        # quando há histórico de venda suficiente, ou pelo método de pico de
        # demanda como fallback (ver `escolher_metodo_estoque_seguranca`).
        vendas_sku = vendas_por_sku.get(sku, vendas_vazio)
        if pd.notna(item_estoque.estoque_minimo):
            estoque_minimo = int(item_estoque.estoque_minimo)
            estoque_minimo_origem = "manual"
        elif detalhe is not None and detalhe["dias_avaliados_erro"] >= MINIMO_DIAS_ERRO_PARA_ESTOQUE_SEGURANCA:
            # Fase 2: variabilidade MEDIDA do erro de previsão no horizonte do
            # lead time (não da demanda bruta — a parte previsível da
            # variação, como dia da semana, datas comerciais e tendência, já
            # está na previsão): z(ABC) × σ do erro da soma em lead_time dias.
            classe_abc = classes_abc_por_sku.get(sku, "C")
            sigma_lead_time = float(sigma_lead_time_por_posicao[posicao])
            estoque_minimo = math.ceil(max(Z_POR_CLASSE_ABC[classe_abc] * sigma_lead_time, 0.0))
            estoque_minimo_origem = "calculado_erro_previsao"
        else:
            dias_historico = dias_historico_por_sku.get(sku, 0)
            metodo = escolher_metodo_estoque_seguranca(dias_historico)
            if metodo == "estatistico":
                desvio = float(desvio_padrao_por_sku.get(sku, 0.0))
                desvio = desvio if pd.notna(desvio) else 0.0
                classe_abc = classes_abc_por_sku.get(sku, "C")
                estoque_minimo_bruto = calcular_estoque_seguranca_estatistico(desvio, lead_time_dias, classe_abc)
                estoque_minimo_origem = "calculado_estatistico"
            else:
                pico = float(pico_demanda_por_sku.get(sku, 0.0))
                lead_time_maximo_dias = int(fornecedor_recomendado["lead_time_maximo_dias"])
                estoque_minimo_bruto = calcular_estoque_seguranca_fallback_pico_demanda(
                    pico_demanda_diaria=pico,
                    lead_time_maximo_dias=lead_time_maximo_dias,
                    demanda_diaria_planejada=velocidade_referencia,
                    lead_time_dias=lead_time_dias,
                )
                estoque_minimo_origem = "calculado_fallback_pico_demanda"
            estoque_minimo = math.ceil(estoque_minimo_bruto)

        if previsao is not None:
            cobertura_bruta = float(cobertura_prevista[posicao])
            cobertura_dias = None if math.isnan(cobertura_bruta) else cobertura_bruta
        else:
            cobertura_dias = calcular_cobertura(estoque_atual, velocidade_referencia)
        data_ruptura = calcular_data_ruptura(hoje, cobertura_dias)
        ponto_pedido = calcular_ponto_pedido(velocidade_lead_time, lead_time_dias, estoque_minimo)
        quantidade_sugerida = calcular_quantidade_sugerida(
            estoque_atual=estoque_atual,
            velocidade_referencia=velocidade_referencia,
            ponto_pedido=ponto_pedido,
            estoque_seguranca=estoque_minimo,
            quantidade_minima_pedido=int(fornecedor_recomendado["quantidade_minima_pedido"]),
            lead_time_dias=lead_time_dias,
        )
        urgencia = classificar_urgencia(
            estoque_atual=estoque_atual,
            velocidade_referencia=velocidade_referencia,
            cobertura_dias=cobertura_dias,
            lead_time_dias=lead_time_dias,
            ponto_pedido=ponto_pedido,
        )

        preco_venda_medio = calcular_preco_venda_medio(vendas_sku)
        margem_estimada = (
            preco_venda_medio - float(fornecedor_recomendado["custo_unitario"])
            if preco_venda_medio is not None
            else None
        )
        margem_percentual = (
            margem_estimada / preco_venda_medio if margem_estimada is not None and preco_venda_medio else None
        )

        custo_estimado_compra = quantidade_sugerida * float(fornecedor_recomendado["custo_unitario"])
        dias_cobertura_compra, custo_mensalizado_compra = calcular_mensalizacao_compra(
            quantidade_sugerida=quantidade_sugerida,
            velocidade_referencia=velocidade_referencia,
            custo_estimado_compra=custo_estimado_compra,
        )

        tem_multiplos_fornecedores = len(fornecedores_sku) > 1
        if tem_multiplos_fornecedores:
            comparativos[sku] = comparar_fornecedores(fornecedores_sku, preco_venda_medio)

        # Capital imobilizado (Fase 1, item 6): dinheiro já parado no estoque
        # atual deste SKU, independente de qualquer compra sugerida.
        # valor_em_excesso_reais isola a parte desse capital que está
        # especificamente em itens sem giro ("Excesso") — os outros status
        # (Crítico/Atenção/OK/Sem Giro) têm capital imobilizado, mas não é
        # capital PARADO no sentido de "devia ter sido vendido e não foi".
        valor_em_estoque_reais = estoque_atual * float(fornecedor_recomendado["custo_unitario"])
        valor_em_excesso_reais = valor_em_estoque_reais if urgencia == "Excesso" else 0.0

        linhas.append(
            {
                "sku": sku,
                "produto": item_estoque.produto,
                "estoque_atual": estoque_atual,
                "estoque_minimo": estoque_minimo,
                "estoque_minimo_origem": estoque_minimo_origem,
                "velocidade_7d_total": float(vel_row["velocidade_7d_total"]),
                "velocidade_14d_total": float(vel_row["velocidade_14d_total"]),
                "velocidade_30d_total": float(vel_row["velocidade_30d_total"]),
                "velocidade_referencia": velocidade_referencia,
                "fonte_velocidade": fonte_velocidade,
                "velocidade_media_movel": velocidade_media_movel,
                "demanda_prevista_lead_time": velocidade_lead_time * lead_time_dias,
                "previsao_periodo_dias": horizonte_reposicao,
                "previsao_periodo": info_previsao["previsao_periodo"] if info_previsao else velocidade_referencia * horizonte_reposicao,
                "previsao_pessimista": info_previsao["previsao_pessimista"] if info_previsao else None,
                "previsao_otimista": info_previsao["previsao_otimista"] if info_previsao else None,
                "confianca_previsao": info_previsao["confianca_previsao"] if info_previsao else None,
                "metodo_previsao": info_previsao["metodo_previsao"] if info_previsao else "media_movel_7_14_30",
                "sigma_erro_diario": info_previsao["sigma_erro_diario"] if info_previsao else None,
                "justificativa_previsao": info_previsao["justificativa_previsao"] if info_previsao else (
                    f"média móvel ponderada 7/14/30 dias: {velocidade_referencia:.1f}/dia".replace(".", ",")
                ),
                "fatores_aplicados": info_previsao["fatores_aplicados"] if info_previsao else [],
                "avisos_previsao": info_previsao["avisos_previsao"] if info_previsao else [],
                "categoria": (detalhe["categoria"] if detalhe else getattr(item_estoque, "categoria", None)),
                "cobertura_dias": cobertura_dias,
                "data_estimada_ruptura": data_ruptura,
                "fornecedor_recomendado": fornecedor_recomendado["fornecedor"],
                "lead_time_dias": lead_time_dias,
                "custo_unitario": float(fornecedor_recomendado["custo_unitario"]),
                "quantidade_minima_pedido": int(fornecedor_recomendado["quantidade_minima_pedido"]),
                "ponto_pedido": ponto_pedido,
                "quantidade_sugerida": quantidade_sugerida,
                "custo_estimado_compra": custo_estimado_compra,
                "dias_cobertura_compra_sugerida": dias_cobertura_compra,
                "custo_mensalizado_compra": custo_mensalizado_compra,
                "urgencia": urgencia,
                "preco_venda_medio": preco_venda_medio,
                "margem_estimada": margem_estimada,
                "margem_percentual": margem_percentual,
                "n_fornecedores": len(fornecedores_sku),
                "tem_multiplos_fornecedores": tem_multiplos_fornecedores,
                "valor_em_estoque_reais": valor_em_estoque_reais,
                "valor_em_excesso_reais": valor_em_excesso_reais,
            }
        )

    ordem_urgencia = {"Crítico": 0, "Atenção": 1, "OK": 2, "Excesso": 3, "Sem Giro": 4}
    resumo = pd.DataFrame(linhas, columns=COLUNAS_RESUMO_SKU)
    if not resumo.empty:
        resumo["_ordem_urgencia"] = resumo["urgencia"].map(ordem_urgencia)
        resumo = resumo.sort_values(["_ordem_urgencia", "cobertura_dias"], na_position="last").drop(
            columns="_ordem_urgencia"
        ).reset_index(drop=True)

    financeiro = calcular_indicadores_financeiros(vendas, resumo)

    return ResultadoAnalise(
        resumo=resumo,
        comparativo_fornecedores=comparativos,
        financeiro=financeiro,
        metodo_demanda="previsao" if previsao is not None else "media_movel",
        versao_metodo_previsao=VERSAO_METODO_PREVISAO if previsao is not None else None,
        previsao=previsao,
        premissas_previsao=list(previsao.premissas) if previsao is not None else [],
        avisos=avisos,
    )


class ErroPrecificacao(ValueError):
    """Levantado quando os percentuais informados somam 100% ou mais —
    nesse caso não existe preço de venda possível (a conta dividiria por
    zero ou por um número negativo)."""


def calcular_preco_venda(
    custo_produto: float,
    margem_desejada_percentual: float,
    despesas_percentual: float = 0.0,
    comissao_percentual: float = 0.0,
    taxa_fixa_canal: float = 0.0,
    embalagem_reais: float = 0.0,
    frete_entrada_percentual: float = 0.0,
    impostos_compra_percentual: float = 0.0,
) -> dict:
    """Precificação reversa: a partir da margem de lucro desejada, calcula
    o preço de venda que, depois de pagar tudo (comissão do canal, imposto,
    frete, embalagem), deixa exatamente essa margem no bolso — em vez de
    "custo × 2", que não corresponde à margem real porque comissão e
    imposto incidem sobre o PREÇO, não sobre o custo.

    Fórmula (markup divisor): preço = custos em R$ por unidade ÷
    (1 − (despesas% + comissão% + margem%)). Todos os percentuais são
    informados em pontos percentuais (ex.: 15 para 15%, não 0.15).

    Levanta `ErroPrecificacao` se despesas% + comissão% + margem% somar
    100% ou mais (não existe preço que resolva essa conta).
    """
    custo_aquisicao = custo_produto * (
        1 + frete_entrada_percentual / 100 + impostos_compra_percentual / 100
    )
    custos_reais_por_unidade = custo_aquisicao + embalagem_reais + taxa_fixa_canal

    soma_percentuais = (despesas_percentual + comissao_percentual + margem_desejada_percentual) / 100
    if soma_percentuais >= 1:
        raise ErroPrecificacao(
            f"Despesas ({despesas_percentual}%) + comissão ({comissao_percentual}%) + margem "
            f"({margem_desejada_percentual}%) somam {soma_percentuais * 100:.1f}% — igual ou acima "
            "de 100%, não existe preço de venda que cubra isso. Reduza a margem desejada ou "
            "revise despesas/comissão."
        )
    preco_venda = custos_reais_por_unidade / (1 - soma_percentuais)

    soma_percentuais_sem_margem = (despesas_percentual + comissao_percentual) / 100
    preco_minimo = (
        custos_reais_por_unidade / (1 - soma_percentuais_sem_margem)
        if soma_percentuais_sem_margem < 1
        else None
    )

    lucro_reais_por_unidade = preco_venda - custos_reais_por_unidade - preco_venda * (
        despesas_percentual + comissao_percentual
    ) / 100

    return {
        "custo_aquisicao_reais": custo_aquisicao,
        "custos_reais_por_unidade": custos_reais_por_unidade,
        "soma_percentuais": soma_percentuais * 100,
        "preco_venda_reais": preco_venda,
        "preco_minimo_reais": preco_minimo,
        "lucro_reais_por_unidade": lucro_reais_por_unidade,
        "margem_desejada_percentual": margem_desejada_percentual,
    }
