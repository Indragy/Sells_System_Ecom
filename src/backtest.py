"""
Backtest: estima, em R$, o quanto o Alfred teria evitado em ruptura de
estoque e em capital parado em excesso, se tivesse sido usado durante um
período histórico já passado.

*** IMPORTANTE *** (mesmo princípio de `analysis.py`): todo número aqui é
calculado em Python determinístico — nenhuma chamada de IA, nenhuma
estimativa "inventada". Mas diferente do resto do sistema, este módulo
reconstrói o passado a partir de uma única fonte real (o estoque ATUAL) e
das vendas já registradas — não existe snapshot diário de estoque
histórico neste sistema, nem histórico de compras já feitas. Por isso o
resultado é sempre uma ESTIMATIVA com premissas explícitas
(`PREMISSAS_BACKTEST`), nunca apresentado como um valor medido/realizado.

Metodologia — ruptura evitada (simulação dia a dia):
1. Reconstrução retroativa da trajetória de estoque "real" (sem Alfred):
   a partir do estoque atual (âncora, no fim da janela) e andando para
   trás com as vendas já registradas — `estoque(dia) = estoque_atual +
   soma(vendas de "dia+1" até hoje)`. Um dia é "ruptura" se o estoque
   reconstruído nesse dia é <= 0. **Limite conhecido**: essa reconstrução
   assume que NENHUMA compra foi feita durante a janela — por isso só
   detecta ruptura ainda em curso (ou muito recente), nunca um episódio no
   meio do período que já tenha sido resolvido por uma reposição real não
   registrada neste sistema (não há histórico de compras aqui).
2. Simulação "com Alfred": caminha a mesma série de vendas para frente, a
   partir do estoque reconstruído no primeiro dia da janela (mesmo ponto
   de partida da trajetória real, para a comparação ser justa). Sempre
   que o estoque simulado cruza o ponto de pedido (mesma fórmula de
   `analysis.calcular_ponto_pedido`) e não há nenhuma compra pendente, uma
   compra sugerida (mesma fórmula de `analysis.calcular_quantidade_sugerida`)
   é "feita" e chega `lead_time_dias` depois.
3. R$ evitado em ruptura = dias de ruptura evitados × velocidade média
   diária × margem estimada por unidade (lucro não realizado — nunca o
   preço de venda cheio).

Metodologia — capital em excesso evitável (comparação estática, NÃO
simulada): a simulação dia a dia do item acima só pode ADICIONAR compras
em relação à trajetória real (nunca removê-las) — por construção, ela
nunca pode mostrar MENOS capital do que a realidade teve, mesmo que o
Alfred jamais tivesse sugerido o excesso que está parado hoje. Por isso o
capital em excesso evitável usa uma conta direta: para SKUs já
classificados "Excesso" hoje (ver `analysis.classificar_urgencia`), compara
o estoque atual com o nível-alvo saudável que a política do Alfred
manteria (cobertura de até `HORIZONTE_COBERTURA_ALVO_DIAS` dias de venda +
estoque de segurança) — a diferença, em R$, é o capital parado acima do
que seria necessário.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from analysis import (
    HORIZONTE_COBERTURA_ALVO_DIAS,
    analisar_skus,
    calcular_ponto_pedido,
    calcular_quantidade_sugerida,
)

JANELA_DIAS_BACKTEST_PADRAO = 90

PREMISSAS_BACKTEST = [
    "O estoque ATUAL é a única âncora real da reconstrução — este sistema não "
    "guarda snapshots diários de estoque nem histórico de compras já feitas, "
    "então a trajetória retroativa é uma estimativa, não um histórico medido.",
    "A reconstrução de ruptura assume que nenhuma compra foi feita durante a "
    "janela — por isso só detecta ruptura ainda em curso ou muito recente, "
    "nunca um episódio no meio do período que já tenha sido resolvido por uma "
    "reposição real não registrada neste sistema.",
    "A demanda do passado é aproximada pelas vendas efetivamente registradas: "
    "se já houve ruptura real no período, a demanda verdadeira pode ter sido "
    "maior que a venda registrada (quem não encontrou o produto não aparece "
    "em vendas.csv) — isso tende a SUBESTIMAR o R$ evitado em ruptura.",
    "Lead time, quantidade mínima de pedido e estoque de segurança usados na "
    "simulação são os valores ATUAIS de cada SKU/fornecedor, aplicados "
    "retroativamente ao período simulado — trocas reais de fornecedor ou de "
    "política de estoque que tenham ocorrido no passado não são reconstituídas.",
    "R$ evitado em ruptura usa a margem estimada por unidade (lucro não "
    "realizado), nunca o faturamento bruto da venda perdida.",
    "O capital em excesso evitável não é simulado dia a dia (ver acima, "
    "'Metodologia — capital em excesso'): é a diferença entre o estoque atual "
    "e um nível-alvo saudável, só para SKUs já classificados \"Excesso\" hoje.",
]


@dataclass
class ResultadoBacktest:
    """Resultado completo do backtest: uma linha por SKU com o detalhe da
    simulação, os totais agregados em R$, e as premissas usadas — sempre
    junto do número, nunca separadas dele."""

    por_sku: pd.DataFrame
    r_evitado_ruptura_reais: float
    r_evitado_excesso_reais: float
    dias_ruptura_evitados_total: int
    janela_dias: int
    premissas: list[str] = field(default_factory=lambda: list(PREMISSAS_BACKTEST))


def _simular_ruptura_sku(
    vendas_diarias: pd.Series,
    estoque_atual: float,
    estoque_minimo: float,
    velocidade_referencia: float,
    lead_time_dias: int,
    quantidade_minima_pedido: int,
    margem_estimada: float | None,
) -> dict:
    """Reconstrução retroativa + simulação "com Alfred" (dia a dia) para um
    único SKU — só a parte de ruptura evitada (ver docstring do módulo para
    por que o excesso evitado usa uma conta separada, não esta simulação).
    `vendas_diarias` é uma série com um valor por dia da janela (dias sem
    venda já vêm como 0, nunca ausentes — ver `executar_backtest`), ordenada
    do dia mais antigo para o mais recente, terminando no último dia antes
    de "hoje"."""
    dias = vendas_diarias.index
    n_dias = len(dias)

    if n_dias == 0:
        return {"dias_ruptura_real": 0, "dias_ruptura_simulado": 0, "dias_ruptura_evitados": 0, "r_evitado_ruptura_reais": 0.0}

    # Reconstrução retroativa da trajetória REAL (sem Alfred): estoque(dia) =
    # estoque_atual + soma(vendas de "dia+1" até o fim da janela) —
    # equivalente a uma soma de sufixo deslocada em um dia.
    soma_sufixo_inclusive = vendas_diarias.iloc[::-1].cumsum().iloc[::-1]
    soma_sufixo_apos = soma_sufixo_inclusive.shift(-1, fill_value=0.0)
    estoque_real = estoque_atual + soma_sufixo_apos

    dias_ruptura_real = int((estoque_real <= 0).sum())

    # Simulação "com Alfred" (forward).
    ponto_pedido = calcular_ponto_pedido(velocidade_referencia, lead_time_dias, estoque_minimo)
    estoque_simulado = float(estoque_real.iloc[0])  # mesmo ponto de partida da trajetória real
    pedido_pendente_qtd = 0.0
    pedido_pendente_chega_em: pd.Timestamp | None = None
    dias_ruptura_simulado = 0

    for dia in dias:
        if pedido_pendente_chega_em is not None and dia >= pedido_pendente_chega_em:
            estoque_simulado += pedido_pendente_qtd
            pedido_pendente_qtd = 0.0
            pedido_pendente_chega_em = None

        estoque_simulado -= float(vendas_diarias.loc[dia])

        if estoque_simulado <= 0:
            dias_ruptura_simulado += 1

        if pedido_pendente_chega_em is None and estoque_simulado <= ponto_pedido:
            quantidade = calcular_quantidade_sugerida(
                estoque_atual=max(estoque_simulado, 0.0),
                velocidade_referencia=velocidade_referencia,
                ponto_pedido=ponto_pedido,
                estoque_seguranca=estoque_minimo,
                quantidade_minima_pedido=quantidade_minima_pedido,
                lead_time_dias=lead_time_dias,
            )
            if quantidade > 0:
                pedido_pendente_qtd = quantidade
                pedido_pendente_chega_em = dia + pd.Timedelta(days=lead_time_dias)

    dias_ruptura_evitados = max(dias_ruptura_real - dias_ruptura_simulado, 0)
    velocidade_media_real = float(vendas_diarias.mean())
    margem_unitaria = margem_estimada if margem_estimada is not None else 0.0
    r_evitado_ruptura = dias_ruptura_evitados * velocidade_media_real * margem_unitaria

    return {
        "dias_ruptura_real": dias_ruptura_real,
        "dias_ruptura_simulado": dias_ruptura_simulado,
        "dias_ruptura_evitados": dias_ruptura_evitados,
        "r_evitado_ruptura_reais": r_evitado_ruptura,
    }


def _capital_excesso_evitavel_reais(
    urgencia: str,
    estoque_atual: float,
    velocidade_referencia: float,
    estoque_minimo: float,
    custo_unitario: float,
    horizonte_dias: int = HORIZONTE_COBERTURA_ALVO_DIAS,
) -> float:
    """Quanto do capital hoje parado num SKU em "Excesso" está acima do
    nível-alvo saudável que a política de reposição do Alfred manteria
    (cobertura de `horizonte_dias` + estoque de segurança). Ver a docstring
    do módulo para por que isso não é simulado dia a dia como a ruptura."""
    if urgencia != "Excesso":
        return 0.0
    nivel_saudavel = velocidade_referencia * horizonte_dias + estoque_minimo
    return max(estoque_atual - nivel_saudavel, 0.0) * custo_unitario


def executar_backtest(
    vendas_historico: pd.DataFrame,
    estoque: pd.DataFrame,
    fornecedores: pd.DataFrame,
    hoje: pd.Timestamp,
    janela_dias: int = JANELA_DIAS_BACKTEST_PADRAO,
) -> ResultadoBacktest:
    """Executa o backtest para todos os SKUs em `estoque`. Reaproveita
    `analysis.analisar_skus` (mesmos dados de entrada) para obter, por SKU,
    os parâmetros já calculados que o backtest usa como política atual do
    Alfred: urgência, estoque_minimo, velocidade_referencia, lead_time_dias,
    quantidade_minima_pedido, custo_unitario e margem_estimada — em vez de
    duplicar essa lógica aqui."""
    resultado_atual = analisar_skus(vendas_historico, estoque, fornecedores, hoje=hoje)

    inicio = (hoje - pd.Timedelta(days=janela_dias)).normalize()
    fim = hoje.normalize()
    dias_janela = pd.date_range(inicio, fim - pd.Timedelta(days=1), freq="D")

    vendas_na_janela = vendas_historico[
        (vendas_historico["data"] >= inicio) & (vendas_historico["data"] < fim)
    ]
    if not vendas_na_janela.empty:
        vendas_diarias_por_sku = (
            vendas_na_janela.groupby([vendas_na_janela["sku"], vendas_na_janela["data"].dt.normalize()])[
                "quantidade"
            ]
            .sum()
            .unstack(fill_value=0.0)
            .reindex(columns=dias_janela, fill_value=0.0)
        )
    else:
        vendas_diarias_por_sku = pd.DataFrame(columns=dias_janela)

    linhas = []
    for linha in resultado_atual.resumo.itertuples(index=False):
        sku = linha.sku
        if sku in vendas_diarias_por_sku.index:
            vendas_diarias = vendas_diarias_por_sku.loc[sku].astype("float64")
        else:
            vendas_diarias = pd.Series(0.0, index=dias_janela)

        margem_estimada = linha.margem_estimada
        if pd.isna(margem_estimada):
            margem_estimada = None

        resultado_ruptura = _simular_ruptura_sku(
            vendas_diarias=vendas_diarias,
            estoque_atual=float(linha.estoque_atual),
            estoque_minimo=float(linha.estoque_minimo),
            velocidade_referencia=float(linha.velocidade_referencia),
            lead_time_dias=int(linha.lead_time_dias),
            quantidade_minima_pedido=int(linha.quantidade_minima_pedido),
            margem_estimada=margem_estimada,
        )
        r_evitado_excesso = _capital_excesso_evitavel_reais(
            urgencia=linha.urgencia,
            estoque_atual=float(linha.estoque_atual),
            velocidade_referencia=float(linha.velocidade_referencia),
            estoque_minimo=float(linha.estoque_minimo),
            custo_unitario=float(linha.custo_unitario),
        )

        linhas.append(
            {
                "sku": sku,
                "produto": linha.produto,
                "urgencia": linha.urgencia,
                **resultado_ruptura,
                "r_evitado_excesso_reais": r_evitado_excesso,
            }
        )

    colunas = [
        "sku",
        "produto",
        "urgencia",
        "dias_ruptura_real",
        "dias_ruptura_simulado",
        "dias_ruptura_evitados",
        "r_evitado_ruptura_reais",
        "r_evitado_excesso_reais",
    ]
    por_sku = pd.DataFrame(linhas, columns=colunas)

    if por_sku.empty:
        r_evitado_ruptura_total = 0.0
        r_evitado_excesso_total = 0.0
        dias_ruptura_evitados_total = 0
    else:
        r_evitado_ruptura_total = float(por_sku["r_evitado_ruptura_reais"].sum())
        r_evitado_excesso_total = float(por_sku["r_evitado_excesso_reais"].sum())
        dias_ruptura_evitados_total = int(por_sku["dias_ruptura_evitados"].sum())

    return ResultadoBacktest(
        por_sku=por_sku,
        r_evitado_ruptura_reais=r_evitado_ruptura_total,
        r_evitado_excesso_reais=r_evitado_excesso_total,
        dias_ruptura_evitados_total=dias_ruptura_evitados_total,
        janela_dias=janela_dias,
    )
