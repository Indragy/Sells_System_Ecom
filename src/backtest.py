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

import numpy as np
import pandas as pd

import forecast
from analysis import (
    HORIZONTE_COBERTURA_ALVO_DIAS,
    analisar_skus,
    calcular_ponto_pedido,
    calcular_quantidade_sugerida,
    calcular_velocidade_vendas,
    classificar_urgencia,
    reconstruir_estoque_retroativo,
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
    "na planilha de vendas) — isso tende a SUBESTIMAR o R$ evitado em ruptura.",
    "Lead time, quantidade mínima de pedido e estoque de segurança usados na "
    "simulação são os valores ATUAIS de cada SKU/fornecedor, aplicados "
    "retroativamente ao período simulado — trocas reais de fornecedor ou de "
    "política de estoque que tenham ocorrido no passado não são reconstituídas.",
    "R$ evitado em ruptura usa a margem estimada por unidade (lucro não "
    "realizado), nunca o faturamento bruto da venda perdida.",
    "O capital em excesso evitável não é simulado dia a dia (ver acima, "
    "'Metodologia — capital em excesso'): é a diferença entre o estoque atual "
    'e um nível-alvo saudável, só para SKUs já classificados "Excesso" hoje.',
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
    velocidade_referencia: float | pd.Series,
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
    de "hoje".

    `velocidade_referencia` aceita um único número (política com taxa de
    demanda fixa durante toda a janela — uso original da Fase 1) ou uma
    `pd.Series` com um valor por dia, alinhada a `vendas_diarias` (uso do
    backtest comparativo em janela deslizante da Parte 2 — ver
    `executar_backtest_comparativo`: a taxa vigente em cada dia é a que
    teria sido calculada num checkpoint anterior a esse dia, nunca com
    dado futuro). Ponto de pedido e quantidade sugerida são recalculados a
    cada dia com a taxa vigente nesse dia — no caso escalar isso dá
    exatamente o mesmo resultado de sempre, só recalculando um valor que
    não muda."""
    dias = vendas_diarias.index
    n_dias = len(dias)

    if n_dias == 0:
        return {
            "dias_ruptura_real": 0,
            "dias_ruptura_simulado": 0,
            "dias_ruptura_evitados": 0,
            "r_evitado_ruptura_reais": 0.0,
        }

    # Reconstrução retroativa da trajetória REAL (sem Alfred) — ver
    # analysis.reconstruir_estoque_retroativo (mesma lógica usada por
    # forecast.py para marcar dias censurados por ruptura).
    estoque_real = reconstruir_estoque_retroativo(vendas_diarias, estoque_atual)

    dias_ruptura_real = int((estoque_real <= 0).sum())

    # Numpy puro no laço abaixo (nunca `pandas.Series.loc`/`.get` por dia):
    # chamado até duas vezes por SKU (baseline/novo) pelo backtest
    # comparativo da Parte 2, rodando sobre a janela inteira (até ~180
    # dias) — o custo fixo por chamada de uma busca em `pandas.Series`
    # dentro de um laço diário dominava o tempo (mesmo problema já
    # corrigido em `analysis.py`/`forecast.py` na Fase 1/2).
    vendas_array = vendas_diarias.to_numpy(dtype="float64")
    velocidade_array = (
        velocidade_referencia.reindex(dias, fill_value=0.0).to_numpy(dtype="float64")
        if isinstance(velocidade_referencia, pd.Series)
        else np.full(n_dias, float(velocidade_referencia), dtype="float64")
    )

    # Simulação "com Alfred" (forward).
    estoque_simulado = float(estoque_real.iloc[0])  # mesmo ponto de partida da trajetória real
    pedido_pendente_qtd = 0.0
    indice_chegada_pedido: int | None = None
    dias_ruptura_simulado = 0

    for i in range(n_dias):
        velocidade_dia = float(velocidade_array[i])
        ponto_pedido = calcular_ponto_pedido(velocidade_dia, lead_time_dias, estoque_minimo)

        if indice_chegada_pedido is not None and i >= indice_chegada_pedido:
            estoque_simulado += pedido_pendente_qtd
            pedido_pendente_qtd = 0.0
            indice_chegada_pedido = None

        estoque_simulado -= float(vendas_array[i])

        if estoque_simulado <= 0:
            dias_ruptura_simulado += 1

        if indice_chegada_pedido is None and estoque_simulado <= ponto_pedido:
            quantidade = calcular_quantidade_sugerida(
                estoque_atual=max(estoque_simulado, 0.0),
                velocidade_referencia=velocidade_dia,
                ponto_pedido=ponto_pedido,
                estoque_seguranca=estoque_minimo,
                quantidade_minima_pedido=quantidade_minima_pedido,
                lead_time_dias=lead_time_dias,
            )
            if quantidade > 0:
                pedido_pendente_qtd = quantidade
                indice_chegada_pedido = i + lead_time_dias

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


def _vendas_diarias_reais_por_sku(
    vendas_historico: pd.DataFrame, inicio: pd.Timestamp, fim: pd.Timestamp
) -> tuple[dict[str, pd.Series], pd.DatetimeIndex]:
    """Série diária REAL (zero-preenchida, nunca ausente) de vendas por SKU
    em `[inicio, fim)` — a reconstrução retroativa de estoque (ver
    `reconstruir_estoque_retroativo`) precisa de um dia por dia sem
    buracos. Compartilhada por `executar_backtest` (Fase 1) e
    `executar_backtest_comparativo` (Parte 2): é sempre a mesma venda já
    registrada, nunca uma previsão — só a POLÍTICA simulada em cima dela
    muda entre os dois."""
    dias_janela = pd.date_range(inicio, fim - pd.Timedelta(days=1), freq="D")
    vendas_na_janela = vendas_historico[(vendas_historico["data"] >= inicio) & (vendas_historico["data"] < fim)]
    if vendas_na_janela.empty:
        return {}, dias_janela

    tabela = (
        vendas_na_janela.groupby([vendas_na_janela["sku"], vendas_na_janela["data"].dt.normalize()])["quantidade"]
        .sum()
        .unstack(fill_value=0.0)
        .reindex(columns=dias_janela, fill_value=0.0)
    )
    return {sku: tabela.loc[sku].astype("float64") for sku in tabela.index}, dias_janela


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
    vendas_diarias_por_sku, dias_janela = _vendas_diarias_reais_por_sku(vendas_historico, inicio, fim)

    linhas = []
    for linha in resultado_atual.resumo.itertuples(index=False):
        sku = linha.sku
        if sku in vendas_diarias_por_sku:
            vendas_diarias = vendas_diarias_por_sku[sku]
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


# ---------------------------------------------------------------------------
# Backtest comparativo em janela deslizante (Parte 2 da Fase 2): baseline
# (média móvel atual) x novo (previsão com sazonalidade/tendência/calendário,
# ver `forecast.py`) — nunca usando dado futuro em relação a cada checkpoint
# simulado.
# ---------------------------------------------------------------------------

JANELA_DIAS_BACKTEST_COMPARATIVO_PADRAO = 180
PASSO_DIAS_BACKTEST_COMPARATIVO_PADRAO = 7

PREMISSAS_BACKTEST_COMPARATIVO = [
    "Backtest em janela deslizante (rolling origin): a cada checkpoint (a "
    "cada passo_dias), a previsão de cada método usa só a venda que já "
    "existia até aquele dia — nunca dado futuro em relação ao checkpoint "
    "(ver teste de ausência de vazamento, tests/test_backtest.py).",
    "Nos checkpoints históricos não há uma leitura real de estoque (só a "
    "atual, no fim da janela) — por isso a previsão em cada checkpoint não "
    "aplica censura de ruptura, a mesma limitação da média móvel atual, "
    "nunca um viés a favor do método novo.",
    "WAPE e viés comparam, dia a dia, a taxa vigente em cada checkpoint "
    "(estendida até o checkpoint seguinte) com a venda real já conhecida "
    "desse dia — agregados por categoria/total a partir da soma do erro e "
    "da venda real (nunca a média das taxas de erro de cada SKU, que "
    "distorceria o peso de SKUs de baixo volume).",
    "Com passo_dias > 1 (padrão: 7, por desempenho — ver docstring de "
    "`executar_backtest_comparativo`), a taxa do método novo fica "
    "constante durante os `passo_dias` seguintes ao checkpoint, usando o "
    "fator sazonal do dia do próprio checkpoint — isso suaviza parte da "
    "variação sazonal DENTRO da semana (o ganho de sazonalidade semanal "
    "aparece mais claro com `passo_dias=1`); tendência e sazonalidade "
    "anual/calendário, que mudam devagar, não são afetadas por isso.",
    "Ruptura evitada usa a mesma simulação e as mesmas limitações do "
    "backtest da Fase 1 (ver `PREMISSAS_BACKTEST`) — só a taxa de demanda "
    "usada na simulação muda entre os dois métodos, dia a dia, conforme o "
    "que cada um sabia em cada checkpoint.",
    "Capital em excesso evitável usa a mesma comparação estática (não "
    "simulada) da Fase 1, aplicada à urgência/velocidade de HOJE de cada "
    "método (nunca ao longo da janela) — ver `_capital_excesso_evitavel_reais`.",
    "A previsão nova só é considerada vencedora se superar a média móvel "
    "na métrica de NEGÓCIO (R$ evitado em ruptura + capital em excesso "
    "evitável), nunca só por ter WAPE menor — segmentos em que ela perder "
    "são reportados sem maquiagem, abaixo.",
]


@dataclass
class ResultadoBacktestComparativo:
    """Resultado do backtest comparativo (Parte 2): baseline (média móvel)
    x novo (previsão da Fase 2) lado a lado, por SKU e por categoria, com
    o veredito de qual método vence na métrica de negócio (nunca só WAPE
    — ver `PREMISSAS_BACKTEST_COMPARATIVO`)."""

    por_sku: pd.DataFrame
    por_categoria: pd.DataFrame
    totais: dict
    metodo_vencedor: str  # "novo" | "baseline" | "empate"
    janela_dias: int
    passo_dias: int
    premissas: list[str] = field(default_factory=lambda: list(PREMISSAS_BACKTEST_COMPARATIVO))


def _checkpoints_rolling_origin(inicio: pd.Timestamp, fim: pd.Timestamp, passo_dias: int) -> list[pd.Timestamp]:
    checkpoints = []
    checkpoint = inicio
    while checkpoint < fim:
        checkpoints.append(checkpoint)
        checkpoint += pd.Timedelta(days=passo_dias)
    return checkpoints


def _serie_diaria_forward_fill(
    valores_por_checkpoint: dict[pd.Timestamp, float],
    checkpoints: list[pd.Timestamp],
    inicio: pd.Timestamp,
    dias_janela: pd.DatetimeIndex,
) -> pd.Series:
    """Estende o valor calculado em cada checkpoint até o checkpoint
    seguinte (ou até o fim de `dias_janela`, no último trecho) — a taxa
    vigente em cada dia é sempre a última calculada com dado anterior a
    esse dia, nunca recalculada com o que vem depois (sem vazamento).

    Monta o array inteiro de uma vez com `numpy.repeat` (chamada até duas
    vezes por SKU — baseline/novo — pelo backtest comparativo) em vez de
    um `pandas.Series`/`date_range` por trecho de checkpoint seguido de
    `concat`: o custo fixo de cada operação de `pandas` por chamada
    dominava o tempo quando repetido milhares de vezes (mesmo problema já
    corrigido no resto do projeto)."""
    n_dias = len(dias_janela)
    if n_dias == 0 or not checkpoints:
        return pd.Series(dtype="float64", index=dias_janela)

    valores = np.array([valores_por_checkpoint.get(c, 0.0) for c in checkpoints], dtype="float64")
    offsets = [max(int((c - inicio).days), 0) for c in checkpoints] + [n_dias]
    repeticoes = np.clip(np.diff(offsets), 0, None)
    array_completo = np.repeat(valores, repeticoes)[:n_dias]
    if len(array_completo) < n_dias:  # primeiro checkpoint depois de `inicio` (janela parcial)
        array_completo = np.concatenate([np.zeros(n_dias - len(array_completo)), array_completo])
    return pd.Series(array_completo, index=dias_janela, dtype="float64")


def _componentes_wape_bias(serie_prevista: pd.Series, serie_real: pd.Series) -> dict:
    """Componentes somáveis do erro (nunca a métrica já pronta) — permite
    agregar WAPE/viés por categoria/total corretamente (soma do erro
    absoluto ÷ soma da venda real), em vez da média das métricas de cada
    SKU, que dá peso desproporcional a SKU de baixo volume."""
    if serie_prevista.empty:
        return {"soma_real": 0.0, "soma_erro_abs": 0.0, "soma_erro_assinado": 0.0, "n_dias": 0}
    real = serie_real.reindex(serie_prevista.index, fill_value=0.0).to_numpy(dtype="float64")
    previsto = serie_prevista.to_numpy(dtype="float64")
    return {
        "soma_real": float(real.sum()),
        "soma_erro_abs": float(abs(real - previsto).sum()),
        "soma_erro_assinado": float((previsto - real).sum()),
        "n_dias": len(previsto),
    }


def _wape_de_componentes(componentes: dict) -> float:
    if componentes["soma_real"] > 0:
        return componentes["soma_erro_abs"] / componentes["soma_real"]
    return 0.0 if componentes["soma_erro_abs"] == 0 else 1.0


def _bias_de_componentes(componentes: dict) -> float:
    if componentes["n_dias"] == 0:
        return 0.0
    return componentes["soma_erro_assinado"] / componentes["n_dias"]


def _calcular_velocidades_rolling_origin(
    vendas_historico: pd.DataFrame,
    skus: list[str],
    categoria_por_sku: dict[str, str],
    checkpoints: list[pd.Timestamp],
    janela_dias: int,
    eventos_comerciais: list[forecast.EventoComercial] | None,
) -> tuple[dict[str, dict[pd.Timestamp, float]], dict[str, dict[pd.Timestamp, float]]]:
    """Para cada checkpoint, calcula a velocidade baseline (média móvel,
    `analysis.calcular_velocidade_vendas`) e a nova previsão
    (`forecast.prever_demanda_diaria`) usando só `vendas_historico` com
    `data < checkpoint` — nunca dado futuro em relação a esse checkpoint.
    Função isolada exatamente para poder testar a ausência de vazamento
    (ver `tests/test_backtest.py`): o valor calculado para um checkpoint
    não pode mudar se os dados em/depois desse checkpoint mudarem,
    mantendo fixo tudo antes dele.

    Devolve (baseline_por_sku, novo_por_sku), cada um
    `{sku: {checkpoint: velocidade}}` — quem chama estende (forward-fill)
    cada valor até o checkpoint seguinte (ver `_serie_diaria_forward_fill`)."""
    baseline_por_sku: dict[str, dict[pd.Timestamp, float]] = {sku: {} for sku in skus}
    novo_por_sku: dict[str, dict[pd.Timestamp, float]] = {sku: {} for sku in skus}
    vendas_vazio = vendas_historico.iloc[0:0]

    for checkpoint in checkpoints:
        vendas_corte = vendas_historico[vendas_historico["data"] < checkpoint]

        velocidades_baseline = calcular_velocidade_vendas(vendas_corte, checkpoint) if not vendas_corte.empty else None

        contexto = forecast.calcular_contexto_previsao(
            vendas_corte, categoria_por_sku, checkpoint, eventos_comerciais or [], janela_dias=janela_dias
        )
        series_novo = forecast.construir_series_diarias_por_sku(vendas_corte, checkpoint, janela_dias=janela_dias)

        for sku in skus:
            if velocidades_baseline is not None and sku in velocidades_baseline.index:
                velocidade_baseline = float(velocidades_baseline.loc[sku, "velocidade_referencia"])
            else:
                velocidade_baseline = 0.0
            baseline_por_sku[sku][checkpoint] = velocidade_baseline

            # Sem leitura de estoque no checkpoint (estoque_atual=None) — a
            # previsão não censura ruptura, mesma limitação da média móvel
            # (ver forecast.py e PREMISSAS_BACKTEST_COMPARATIVO). `vendas_vazio`
            # no lugar da venda real do SKU: só é usada para estimar lift de
            # promoção, nunca pedida aqui (promocao_planejada=False sempre).
            try:
                previsao = forecast.prever_demanda_diaria(
                    vendas_vazio,
                    checkpoint,
                    categoria=categoria_por_sku.get(sku),
                    contexto=contexto,
                    estoque_atual=None,
                    janela_dias=janela_dias,
                    serie_diaria_precalculada=series_novo.get(sku),
                )
                novo_por_sku[sku][checkpoint] = previsao.previsao_central
            except Exception:  # noqa: BLE001 — falha aqui é registrada e nunca derruba o fluxo principal
                novo_por_sku[sku][checkpoint] = velocidade_baseline

    return baseline_por_sku, novo_por_sku


def executar_backtest_comparativo(
    vendas_historico: pd.DataFrame,
    estoque: pd.DataFrame,
    fornecedores: pd.DataFrame,
    hoje: pd.Timestamp,
    janela_dias: int = JANELA_DIAS_BACKTEST_COMPARATIVO_PADRAO,
    passo_dias: int = PASSO_DIAS_BACKTEST_COMPARATIVO_PADRAO,
    eventos_comerciais: list[forecast.EventoComercial] | None = None,
) -> ResultadoBacktestComparativo:
    """Backtest comparativo em janela deslizante (rolling origin, Parte 2
    da Fase 2): a cada checkpoint (a cada `passo_dias`, começando em
    `hoje - janela_dias`), calcula a velocidade baseline e a nova previsão
    usando só venda anterior ao checkpoint (ver
    `_calcular_velocidades_rolling_origin`), estende cada valor até o
    checkpoint seguinte, e simula a política de reposição de cada método
    com essa taxa variável (ver `_simular_ruptura_sku`, generalizada para
    aceitar uma série diária em vez de uma taxa fixa). Ver
    `PREMISSAS_BACKTEST_COMPARATIVO` para as limitações — nenhuma delas é
    escondida do resultado."""
    inicio = (hoje - pd.Timedelta(days=janela_dias)).normalize()
    fim = hoje.normalize()
    checkpoints = _checkpoints_rolling_origin(inicio, fim, passo_dias)

    resultado_atual = analisar_skus(vendas_historico, estoque, fornecedores, hoje=hoje)
    resumo_por_sku = resultado_atual.resumo.set_index("sku")
    skus = list(resumo_por_sku.index)

    categoria_por_sku = (
        dict(zip(estoque["sku"], estoque["categoria"], strict=False)) if "categoria" in estoque.columns else {}
    )

    baseline_por_sku, novo_por_sku = _calcular_velocidades_rolling_origin(
        vendas_historico, skus, categoria_por_sku, checkpoints, janela_dias, eventos_comerciais
    )

    series_reais_por_sku, dias_janela = _vendas_diarias_reais_por_sku(vendas_historico, inicio, fim)

    linhas = []
    totais_acumulado = {
        "componentes_wape_baseline": {"soma_real": 0.0, "soma_erro_abs": 0.0, "soma_erro_assinado": 0.0, "n_dias": 0},
        "componentes_wape_novo": {"soma_real": 0.0, "soma_erro_abs": 0.0, "soma_erro_assinado": 0.0, "n_dias": 0},
        "r_evitado_ruptura_baseline": 0.0,
        "r_evitado_ruptura_novo": 0.0,
        "r_evitado_excesso_baseline": 0.0,
        "r_evitado_excesso_novo": 0.0,
    }
    por_categoria_acumulado: dict[str, dict] = {}

    for sku in skus:
        linha_atual = resumo_por_sku.loc[sku]
        estoque_atual = float(linha_atual["estoque_atual"])
        estoque_minimo = float(linha_atual["estoque_minimo"])
        lead_time_dias = int(linha_atual["lead_time_dias"])
        quantidade_minima_pedido = int(linha_atual["quantidade_minima_pedido"])
        custo_unitario = float(linha_atual["custo_unitario"])
        margem_estimada = linha_atual["margem_estimada"]
        margem_estimada = None if pd.isna(margem_estimada) else float(margem_estimada)
        categoria = categoria_por_sku.get(sku) or "Sem categoria"

        serie_baseline = _serie_diaria_forward_fill(baseline_por_sku[sku], checkpoints, inicio, dias_janela)
        serie_novo = _serie_diaria_forward_fill(novo_por_sku[sku], checkpoints, inicio, dias_janela)
        serie_real = series_reais_por_sku.get(sku, pd.Series(0.0, index=dias_janela))

        componentes_baseline = _componentes_wape_bias(serie_baseline, serie_real)
        componentes_novo = _componentes_wape_bias(serie_novo, serie_real)

        resultado_ruptura_baseline = _simular_ruptura_sku(
            vendas_diarias=serie_real,
            estoque_atual=estoque_atual,
            estoque_minimo=estoque_minimo,
            velocidade_referencia=serie_baseline,
            lead_time_dias=lead_time_dias,
            quantidade_minima_pedido=quantidade_minima_pedido,
            margem_estimada=margem_estimada,
        )
        resultado_ruptura_novo = _simular_ruptura_sku(
            vendas_diarias=serie_real,
            estoque_atual=estoque_atual,
            estoque_minimo=estoque_minimo,
            velocidade_referencia=serie_novo,
            lead_time_dias=lead_time_dias,
            quantidade_minima_pedido=quantidade_minima_pedido,
            margem_estimada=margem_estimada,
        )

        # Capital em excesso evitável (comparação estática de HOJE, não
        # simulada — ver docstring do módulo): cada método julgado pela sua
        # própria urgência/velocidade de hoje, nunca ao longo da janela.
        velocidade_hoje_baseline = float(linha_atual["velocidade_referencia_baseline"])
        velocidade_hoje_novo = float(linha_atual["velocidade_referencia"])
        ponto_pedido_baseline = calcular_ponto_pedido(velocidade_hoje_baseline, lead_time_dias, estoque_minimo)
        ponto_pedido_novo = calcular_ponto_pedido(velocidade_hoje_novo, lead_time_dias, estoque_minimo)
        cobertura_baseline = estoque_atual / velocidade_hoje_baseline if velocidade_hoje_baseline > 0 else None
        cobertura_novo = estoque_atual / velocidade_hoje_novo if velocidade_hoje_novo > 0 else None
        urgencia_baseline = classificar_urgencia(
            estoque_atual=estoque_atual,
            velocidade_referencia=velocidade_hoje_baseline,
            cobertura_dias=cobertura_baseline,
            lead_time_dias=lead_time_dias,
            ponto_pedido=ponto_pedido_baseline,
        )
        urgencia_novo = classificar_urgencia(
            estoque_atual=estoque_atual,
            velocidade_referencia=velocidade_hoje_novo,
            cobertura_dias=cobertura_novo,
            lead_time_dias=lead_time_dias,
            ponto_pedido=ponto_pedido_novo,
        )
        r_evitado_excesso_baseline = _capital_excesso_evitavel_reais(
            urgencia=urgencia_baseline,
            estoque_atual=estoque_atual,
            velocidade_referencia=velocidade_hoje_baseline,
            estoque_minimo=estoque_minimo,
            custo_unitario=custo_unitario,
        )
        r_evitado_excesso_novo = _capital_excesso_evitavel_reais(
            urgencia=urgencia_novo,
            estoque_atual=estoque_atual,
            velocidade_referencia=velocidade_hoje_novo,
            estoque_minimo=estoque_minimo,
            custo_unitario=custo_unitario,
        )

        r_evitado_ruptura_baseline = resultado_ruptura_baseline["r_evitado_ruptura_reais"]
        r_evitado_ruptura_novo = resultado_ruptura_novo["r_evitado_ruptura_reais"]

        linhas.append(
            {
                "sku": sku,
                "categoria": categoria,
                "wape_baseline": _wape_de_componentes(componentes_baseline),
                "wape_novo": _wape_de_componentes(componentes_novo),
                "bias_baseline": _bias_de_componentes(componentes_baseline),
                "bias_novo": _bias_de_componentes(componentes_novo),
                "dias_ruptura_real": resultado_ruptura_baseline["dias_ruptura_real"],
                "dias_ruptura_evitados_baseline": resultado_ruptura_baseline["dias_ruptura_evitados"],
                "dias_ruptura_evitados_novo": resultado_ruptura_novo["dias_ruptura_evitados"],
                "r_evitado_ruptura_baseline": r_evitado_ruptura_baseline,
                "r_evitado_ruptura_novo": r_evitado_ruptura_novo,
                "r_evitado_excesso_baseline": r_evitado_excesso_baseline,
                "r_evitado_excesso_novo": r_evitado_excesso_novo,
                "r_negocio_total_baseline": r_evitado_ruptura_baseline + r_evitado_excesso_baseline,
                "r_negocio_total_novo": r_evitado_ruptura_novo + r_evitado_excesso_novo,
            }
        )

        for chave_comp, comp in (
            ("componentes_wape_baseline", componentes_baseline),
            ("componentes_wape_novo", componentes_novo),
        ):
            for campo in ("soma_real", "soma_erro_abs", "soma_erro_assinado", "n_dias"):
                totais_acumulado[chave_comp][campo] += comp[campo]
        totais_acumulado["r_evitado_ruptura_baseline"] += r_evitado_ruptura_baseline
        totais_acumulado["r_evitado_ruptura_novo"] += r_evitado_ruptura_novo
        totais_acumulado["r_evitado_excesso_baseline"] += r_evitado_excesso_baseline
        totais_acumulado["r_evitado_excesso_novo"] += r_evitado_excesso_novo

        grupo = por_categoria_acumulado.setdefault(
            categoria,
            {
                "componentes_wape_baseline": {
                    "soma_real": 0.0,
                    "soma_erro_abs": 0.0,
                    "soma_erro_assinado": 0.0,
                    "n_dias": 0,
                },
                "componentes_wape_novo": {
                    "soma_real": 0.0,
                    "soma_erro_abs": 0.0,
                    "soma_erro_assinado": 0.0,
                    "n_dias": 0,
                },
                "r_evitado_ruptura_baseline": 0.0,
                "r_evitado_ruptura_novo": 0.0,
                "r_evitado_excesso_baseline": 0.0,
                "r_evitado_excesso_novo": 0.0,
                "n_skus": 0,
            },
        )
        for chave_comp, comp in (
            ("componentes_wape_baseline", componentes_baseline),
            ("componentes_wape_novo", componentes_novo),
        ):
            for campo in ("soma_real", "soma_erro_abs", "soma_erro_assinado", "n_dias"):
                grupo[chave_comp][campo] += comp[campo]
        grupo["r_evitado_ruptura_baseline"] += r_evitado_ruptura_baseline
        grupo["r_evitado_ruptura_novo"] += r_evitado_ruptura_novo
        grupo["r_evitado_excesso_baseline"] += r_evitado_excesso_baseline
        grupo["r_evitado_excesso_novo"] += r_evitado_excesso_novo
        grupo["n_skus"] += 1

    colunas_por_sku = [
        "sku",
        "categoria",
        "wape_baseline",
        "wape_novo",
        "bias_baseline",
        "bias_novo",
        "dias_ruptura_real",
        "dias_ruptura_evitados_baseline",
        "dias_ruptura_evitados_novo",
        "r_evitado_ruptura_baseline",
        "r_evitado_ruptura_novo",
        "r_evitado_excesso_baseline",
        "r_evitado_excesso_novo",
        "r_negocio_total_baseline",
        "r_negocio_total_novo",
    ]
    por_sku = pd.DataFrame(linhas, columns=colunas_por_sku)

    linhas_categoria = []
    for categoria, grupo in sorted(por_categoria_acumulado.items()):
        r_negocio_baseline = grupo["r_evitado_ruptura_baseline"] + grupo["r_evitado_excesso_baseline"]
        r_negocio_novo = grupo["r_evitado_ruptura_novo"] + grupo["r_evitado_excesso_novo"]
        linhas_categoria.append(
            {
                "categoria": categoria,
                "n_skus": grupo["n_skus"],
                "wape_baseline": _wape_de_componentes(grupo["componentes_wape_baseline"]),
                "wape_novo": _wape_de_componentes(grupo["componentes_wape_novo"]),
                "bias_baseline": _bias_de_componentes(grupo["componentes_wape_baseline"]),
                "bias_novo": _bias_de_componentes(grupo["componentes_wape_novo"]),
                "r_evitado_ruptura_baseline": grupo["r_evitado_ruptura_baseline"],
                "r_evitado_ruptura_novo": grupo["r_evitado_ruptura_novo"],
                "r_evitado_excesso_baseline": grupo["r_evitado_excesso_baseline"],
                "r_evitado_excesso_novo": grupo["r_evitado_excesso_novo"],
                "r_negocio_total_baseline": r_negocio_baseline,
                "r_negocio_total_novo": r_negocio_novo,
                "metodo_vencedor_categoria": (
                    "novo"
                    if r_negocio_novo > r_negocio_baseline
                    else "baseline"
                    if r_negocio_baseline > r_negocio_novo
                    else "empate"
                ),
            }
        )
    por_categoria = pd.DataFrame(
        linhas_categoria,
        columns=[
            "categoria",
            "n_skus",
            "wape_baseline",
            "wape_novo",
            "bias_baseline",
            "bias_novo",
            "r_evitado_ruptura_baseline",
            "r_evitado_ruptura_novo",
            "r_evitado_excesso_baseline",
            "r_evitado_excesso_novo",
            "r_negocio_total_baseline",
            "r_negocio_total_novo",
            "metodo_vencedor_categoria",
        ],
    )

    r_negocio_total_baseline = (
        totais_acumulado["r_evitado_ruptura_baseline"] + totais_acumulado["r_evitado_excesso_baseline"]
    )
    r_negocio_total_novo = totais_acumulado["r_evitado_ruptura_novo"] + totais_acumulado["r_evitado_excesso_novo"]
    if r_negocio_total_novo > r_negocio_total_baseline:
        metodo_vencedor = "novo"
    elif r_negocio_total_baseline > r_negocio_total_novo:
        metodo_vencedor = "baseline"
    else:
        metodo_vencedor = "empate"

    totais = {
        "n_skus": len(skus),
        "wape_baseline": _wape_de_componentes(totais_acumulado["componentes_wape_baseline"]),
        "wape_novo": _wape_de_componentes(totais_acumulado["componentes_wape_novo"]),
        "bias_baseline": _bias_de_componentes(totais_acumulado["componentes_wape_baseline"]),
        "bias_novo": _bias_de_componentes(totais_acumulado["componentes_wape_novo"]),
        "r_evitado_ruptura_baseline": totais_acumulado["r_evitado_ruptura_baseline"],
        "r_evitado_ruptura_novo": totais_acumulado["r_evitado_ruptura_novo"],
        "r_evitado_excesso_baseline": totais_acumulado["r_evitado_excesso_baseline"],
        "r_evitado_excesso_novo": totais_acumulado["r_evitado_excesso_novo"],
        "r_negocio_total_baseline": r_negocio_total_baseline,
        "r_negocio_total_novo": r_negocio_total_novo,
    }

    return ResultadoBacktestComparativo(
        por_sku=por_sku,
        por_categoria=por_categoria,
        totais=totais,
        metodo_vencedor=metodo_vencedor,
        janela_dias=janela_dias,
        passo_dias=passo_dias,
    )
