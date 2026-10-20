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

from analysis import (
    HORIZONTE_COBERTURA_ALVO_DIAS,
    LIMIAR_EXCESSO_DIAS,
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


# ===========================================================================
# Fase 2 — Backtest COMPARATIVO em janela deslizante (rolling origin):
# baseline (média móvel 7/14/30 da Fase 1) × previsão de demanda (forecast.py)
# ===========================================================================
#
# Diferente de `executar_backtest` acima (que reconstrói o passado a partir
# do estoque atual), aqui os dois métodos são postos para operar a MESMA
# política de reposição (ponto de pedido, quantidade sugerida com MOQ, lead
# time — exatamente `analysis.analisar_skus`) sobre a MESMA demanda real,
# a partir do MESMO estoque inicial, e o que muda é só a estimativa de
# demanda. A cada origem (uma por semana), cada método recalcula seus
# parâmetros usando SOMENTE vendas anteriores à origem (sem vazamento
# temporal — ver `_parametros_na_origem` e o teste de vazamento).

N_ORIGENS_COMPARACAO = 8
PASSO_ORIGENS_DIAS = 7
# Custo de carregar estoque (custo de capital, armazenagem, obsolescência)
# por mês, sobre o capital imobilizado médio. Premissa explícita e
# parametrizável — entra na métrica de negócio que decide a aprovação.
TAXA_CUSTO_CAPITAL_MENSAL = 0.02
# Estoque inicial da simulação (igual para os dois métodos): demanda real
# média diária × (lead time + 14 dias).
DIAS_FOLGA_ESTOQUE_INICIAL = 14
METODOS_COMPARACAO = {"baseline": "media_movel", "previsao": "previsao"}


@dataclass
class ResultadoComparacao:
    """Resultado do backtest comparativo. `por_sku` tem as métricas dos dois
    métodos lado a lado e as diferenças (baseline − previsão: positivo =
    a previsão evitou); `total` resume tudo; `aprovado` = a previsão
    reduziu o custo total de negócio (venda perdida + custo do capital
    imobilizado) em relação ao baseline."""

    por_sku: pd.DataFrame
    por_categoria: pd.DataFrame
    total: dict
    aprovado: bool
    origens: list
    inicio: pd.Timestamp
    fim: pd.Timestamp
    parametros_por_origem: pd.DataFrame
    premissas: list[str] = field(default_factory=list)


def _promocoes_do_historico(vendas: pd.DataFrame) -> pd.DataFrame | None:
    """Blocos contínuos de dias com `em_promocao` por SKU, no formato de
    `ingest.ler_promocoes_planejadas` — usados como "promoções planejadas"
    nas origens anteriores a eles (o comprador as conhecia antes)."""
    if "em_promocao" not in vendas.columns:
        return None
    dias = (
        vendas.loc[vendas["em_promocao"].fillna(False).astype(bool), ["sku", "data"]]
        .assign(data=lambda d: d["data"].dt.normalize())
        .drop_duplicates()
        .sort_values(["sku", "data"])
    )
    if dias.empty:
        return None
    novo_bloco = (dias["data"].diff().dt.days != 1) | (dias["sku"] != dias["sku"].shift())
    dias["bloco"] = novo_bloco.cumsum()
    blocos = dias.groupby("bloco").agg(sku=("sku", "first"), data_inicio=("data", "min"), data_fim=("data", "max"))
    blocos["categoria"] = pd.NA
    blocos["descricao"] = "promoção do período avaliado"
    return blocos.reset_index(drop=True)[["sku", "categoria", "data_inicio", "data_fim", "descricao"]]


def _parametros_na_origem(
    vendas: pd.DataFrame,
    estoque: pd.DataFrame,
    fornecedores: pd.DataFrame,
    origem: pd.Timestamp,
    metodo: str,
    promocoes_planejadas: pd.DataFrame | None = None,
    calendario: list | None = None,
    dias_previsao: int = PASSO_ORIGENS_DIAS,
) -> tuple[pd.DataFrame, np.ndarray]:
    """Parâmetros da política de reposição de cada SKU NA DATA `origem`,
    calculados por `analisar_skus` só com vendas ANTERIORES à origem.
    Devolve (parâmetros por SKU, previsão diária SKU × `dias_previsao`).

    O estoque atual informado à análise é neutro (1 unidade): os parâmetros
    usados aqui (ponto de pedido, estoque de segurança, demanda do horizonte
    de reposição) não dependem dele, e o estoque real de uma data passada
    não é conhecido."""
    historico = vendas.loc[vendas["data"] < origem]
    estoque_neutro = estoque.copy()
    estoque_neutro["estoque_atual"] = 1
    promocoes_futuras = None
    if promocoes_planejadas is not None and metodo == "previsao":
        promocoes_futuras = promocoes_planejadas.loc[promocoes_planejadas["data_fim"] >= origem]
    resultado = analisar_skus(
        historico,
        estoque_neutro,
        fornecedores,
        hoje=origem,
        metodo=metodo,
        promocoes_planejadas=promocoes_futuras,
        calendario=calendario,
    )
    resumo = resultado.resumo.set_index("sku").reindex(estoque["sku"])
    parametros = pd.DataFrame(
        {
            "ponto_pedido": resumo["ponto_pedido"].astype(float),
            "estoque_seguranca": resumo["estoque_minimo"].astype(float),
            "demanda_reposicao": (resumo["velocidade_referencia"] * resumo["previsao_periodo_dias"]).astype(float),
            "dias_reposicao": resumo["previsao_periodo_dias"].astype(float),
            "lead_time_dias": resumo["lead_time_dias"].astype(int),
            "quantidade_minima_pedido": resumo["quantidade_minima_pedido"].astype(float),
            "custo_unitario": resumo["custo_unitario"].astype(float),
            "margem_estimada": resumo["margem_estimada"].astype(float),
            "preco_venda_medio": resumo["preco_venda_medio"].astype(float),
            "categoria": resumo["categoria"],
            "confianca_previsao": resumo["confianca_previsao"],
        },
        index=resumo.index,
    )
    if resultado.previsao is not None:
        posicao = {s: i for i, s in enumerate(resultado.previsao.skus)}
        idx = [posicao[s] for s in parametros.index]
        diaria = resultado.previsao.diaria[idx, :dias_previsao]
    else:
        diaria = np.repeat(resumo["velocidade_referencia"].to_numpy(dtype=float)[:, None], dias_previsao, axis=1)
    return parametros, diaria


def _matriz_demanda(demanda: pd.DataFrame, skus: pd.Index, dias: pd.DatetimeIndex) -> np.ndarray:
    D = np.zeros((len(skus), len(dias)))
    if demanda.empty or len(dias) == 0:
        return D
    i = skus.get_indexer(demanda["sku"])
    d = (demanda["data"].dt.normalize() - dias[0]).dt.days.to_numpy()
    ok = (i >= 0) & (d >= 0) & (d < len(dias))
    np.add.at(D, (i[ok], d[ok]), demanda["quantidade"].to_numpy(dtype=float)[ok])
    return D


def _simular_politica(
    real: np.ndarray,
    parametros_por_origem: list[pd.DataFrame],
    estoque_inicial: np.ndarray,
    passo: int,
) -> dict:
    """Simula a política de reposição dia a dia (vetorizado entre SKUs).
    Cada dia usa os parâmetros da origem mais recente. Pede quando a
    POSIÇÃO de estoque (em mãos + em trânsito) chega ao ponto de pedido; a
    quantidade é a mesma fórmula de `analysis.calcular_quantidade_sugerida`
    (demanda do horizonte de reposição + estoque de segurança − posição,
    respeitando o MOQ); a compra chega `lead_time_dias` depois."""
    n, D = real.shape
    lead = parametros_por_origem[0]["lead_time_dias"].to_numpy(dtype=int)
    chegadas = np.zeros((n, D + int(lead.max(initial=0)) + 1))
    em_maos = estoque_inicial.astype(float).copy()
    em_transito = np.zeros(n)
    dias_ruptura = np.zeros(n)
    perdidas = np.zeros(n)
    soma_estoque = np.zeros(n)
    estoque_fim_dia = np.zeros((n, D))
    linhas = np.arange(n)
    for d in range(D):
        p = parametros_por_origem[min(d // passo, len(parametros_por_origem) - 1)]
        em_maos += chegadas[:, d]
        em_transito -= chegadas[:, d]
        vendido = np.minimum(em_maos, real[:, d])
        faltou = real[:, d] - vendido
        em_maos -= vendido
        dias_ruptura += faltou > 1e-9
        perdidas += faltou

        posicao = em_maos + em_transito
        ponto = p["ponto_pedido"].to_numpy()
        necessidade = p["demanda_reposicao"].to_numpy() + p["estoque_seguranca"].to_numpy() - posicao
        pedir = (posicao <= ponto) & (necessidade > 0)
        quantidade = np.where(pedir, np.ceil(np.maximum(necessidade, p["quantidade_minima_pedido"].to_numpy())), 0.0)
        chegadas[linhas, d + lead] += quantidade
        em_transito += quantidade

        soma_estoque += em_maos
        estoque_fim_dia[:, d] = em_maos
    return {
        "dias_ruptura": dias_ruptura,
        "unidades_perdidas": perdidas,
        "estoque_medio": soma_estoque / max(D, 1),
        "estoque_fim_dia": estoque_fim_dia,
    }


def comparar_metodos(
    vendas: pd.DataFrame,
    estoque: pd.DataFrame,
    fornecedores: pd.DataFrame,
    hoje: pd.Timestamp,
    n_origens: int = N_ORIGENS_COMPARACAO,
    passo_dias: int = PASSO_ORIGENS_DIAS,
    demanda: pd.DataFrame | None = None,
    promocoes_planejadas: pd.DataFrame | None = None,
    usar_promocoes_do_periodo: bool = True,
    calendario: list | None = None,
    taxa_custo_capital_mensal: float = TAXA_CUSTO_CAPITAL_MENSAL,
) -> ResultadoComparacao:
    """Backtest em janela deslizante: origens em `hoje − n_origens×passo`,
    ..., `hoje − passo`; o período avaliado vai da primeira origem até
    `hoje` (exclusive). Ver o comentário do bloco acima e `PREMISSAS_COMPARACAO`.

    `demanda`: demanda diária real (sku, data, quantidade), quando
    conhecida (dados sintéticos). Sem ela, usa as vendas registradas — em
    dia de ruptura a demanda real era maior que a venda (premissa).
    `promocoes_planejadas`: promoções que o comprador teria informado. Com
    `usar_promocoes_do_periodo`, as promoções da coluna `em_promocao` também
    contam como planejadas (só para a previsão; a média móvel não usa)."""
    hoje = pd.Timestamp(hoje).normalize()
    inicio = hoje - pd.Timedelta(days=n_origens * passo_dias)
    origens = [inicio + pd.Timedelta(days=k * passo_dias) for k in range(n_origens)]
    dias = pd.date_range(inicio, hoje - pd.Timedelta(days=1), freq="D")
    skus = pd.Index(estoque["sku"], dtype="object")

    promocoes = promocoes_planejadas
    if usar_promocoes_do_periodo:
        do_historico = _promocoes_do_historico(vendas)
        if do_historico is not None:
            promocoes = do_historico if promocoes is None else pd.concat([promocoes, do_historico], ignore_index=True)

    fonte_demanda = demanda if demanda is not None else vendas
    real = _matriz_demanda(fonte_demanda, skus, dias)
    # Dias com ruptura registrada no período avaliado não entram no erro de
    # previsão (a demanda verdadeira daquele dia é desconhecida) — só quando
    # a demanda real não foi informada.
    excluir_do_erro = np.zeros_like(real, dtype=bool)
    if demanda is None and "em_ruptura" in vendas.columns:
        rupt = vendas.loc[vendas["em_ruptura"].fillna(False).astype(bool)]
        excluir_do_erro = _matriz_demanda(rupt.assign(quantidade=1.0), skus, dias) > 0

    parametros: dict[str, list[pd.DataFrame]] = {m: [] for m in METODOS_COMPARACAO}
    previsoes: dict[str, list[np.ndarray]] = {m: [] for m in METODOS_COMPARACAO}
    registros_parametros = []
    for origem in origens:
        for rotulo, metodo in METODOS_COMPARACAO.items():
            p, diaria = _parametros_na_origem(
                vendas, estoque, fornecedores, origem, metodo, promocoes, calendario, passo_dias
            )
            parametros[rotulo].append(p)
            previsoes[rotulo].append(diaria)
            registros_parametros.append(
                p[["ponto_pedido", "estoque_seguranca", "demanda_reposicao"]]
                .assign(origem=origem, metodo=rotulo, previsao_proximos_dias=diaria.sum(axis=1))
                .reset_index()
            )

    base0 = parametros["baseline"][0]
    custo = base0["custo_unitario"].to_numpy()
    margem = np.nan_to_num(base0["margem_estimada"].to_numpy(), nan=0.0)
    margem = np.clip(margem, 0, None)
    preco = np.nan_to_num(base0["preco_venda_medio"].to_numpy(), nan=0.0)
    media_real = real.mean(axis=1) if real.shape[1] else np.zeros(len(skus))
    estoque_inicial = np.round(media_real * (base0["lead_time_dias"].to_numpy() + DIAS_FOLGA_ESTOQUE_INICIAL))
    n_dias = len(dias)

    colunas: dict[str, np.ndarray] = {}
    for rotulo in METODOS_COMPARACAO:
        sim = _simular_politica(real, parametros[rotulo], estoque_inicial, passo_dias)
        # Erro de previsão por bloco semanal (soma prevista × soma real).
        erro_abs = np.zeros(len(skus))
        erro = np.zeros(len(skus))
        real_soma = np.zeros(len(skus))
        for k, diaria in enumerate(previsoes[rotulo]):
            d0 = k * passo_dias
            d1 = min(d0 + passo_dias, n_dias)
            avaliar = ~excluir_do_erro[:, d0:d1]
            prev = np.where(avaliar, diaria[:, : d1 - d0], 0).sum(axis=1)
            obs = np.where(avaliar, real[:, d0:d1], 0).sum(axis=1)
            erro_abs += np.abs(prev - obs)
            erro += prev - obs
            real_soma += obs
        excesso_unidades = np.clip(sim["estoque_fim_dia"] - LIMIAR_EXCESSO_DIAS * media_real[:, None], 0, None)
        capital_medio = sim["estoque_medio"] * custo
        venda_perdida = sim["unidades_perdidas"] * margem
        custo_capital = capital_medio * taxa_custo_capital_mensal * n_dias / 30
        colunas |= {
            f"wape_{rotulo}": np.divide(erro_abs, real_soma, out=np.full(len(skus), np.nan), where=real_soma > 0),
            f"vies_{rotulo}": np.divide(erro, real_soma, out=np.full(len(skus), np.nan), where=real_soma > 0),
            f"erro_abs_{rotulo}": erro_abs,
            f"erro_{rotulo}": erro,
            f"dias_ruptura_{rotulo}": sim["dias_ruptura"],
            f"unidades_perdidas_{rotulo}": sim["unidades_perdidas"],
            f"venda_perdida_reais_{rotulo}": venda_perdida,
            f"faturamento_perdido_reais_{rotulo}": sim["unidades_perdidas"] * preco,
            f"capital_imobilizado_medio_reais_{rotulo}": capital_medio,
            f"excesso_medio_reais_{rotulo}": excesso_unidades.mean(axis=1) * custo if n_dias else np.zeros(len(skus)),
            f"custo_capital_reais_{rotulo}": custo_capital,
            f"custo_total_reais_{rotulo}": venda_perdida + custo_capital,
        }

    por_sku = pd.DataFrame({"sku": skus, "categoria": base0["categoria"].to_numpy(), "demanda_real": real.sum(axis=1)} | colunas)
    por_sku["confianca_previsao"] = parametros["previsao"][-1]["confianca_previsao"].to_numpy()
    por_sku = _adicionar_diferencas(por_sku)

    por_categoria = _agregar(por_sku, por_sku["categoria"].fillna("(sem categoria)"))
    total_df = _agregar(por_sku, pd.Series("Total", index=por_sku.index))
    total = total_df.iloc[0].to_dict()
    total["n_skus"] = int(len(por_sku))
    total["n_skus_piorou"] = int(por_sku["piorou"].sum())
    total["n_skus_melhorou"] = int((por_sku["ganho_total_reais"] > 0.005).sum())
    aprovado = bool(total["ganho_total_reais"] > 0)

    return ResultadoComparacao(
        por_sku=por_sku,
        por_categoria=por_categoria,
        total=total,
        aprovado=aprovado,
        origens=origens,
        inicio=inicio,
        fim=hoje,
        parametros_por_origem=pd.concat(registros_parametros, ignore_index=True) if registros_parametros else pd.DataFrame(),
        premissas=_premissas_comparacao(n_origens, passo_dias, taxa_custo_capital_mensal, demanda is not None,
                                        usar_promocoes_do_periodo),
    )


def _adicionar_diferencas(df: pd.DataFrame) -> pd.DataFrame:
    """Baseline − previsão: positivo = a previsão evitou/economizou."""
    df["dias_ruptura_evitados"] = df["dias_ruptura_baseline"] - df["dias_ruptura_previsao"]
    df["venda_perdida_evitada_reais"] = df["venda_perdida_reais_baseline"] - df["venda_perdida_reais_previsao"]
    df["excesso_evitado_reais"] = df["excesso_medio_reais_baseline"] - df["excesso_medio_reais_previsao"]
    df["capital_liberado_reais"] = (
        df["capital_imobilizado_medio_reais_baseline"] - df["capital_imobilizado_medio_reais_previsao"]
    )
    df["ganho_total_reais"] = df["custo_total_reais_baseline"] - df["custo_total_reais_previsao"]
    df["piorou"] = df["ganho_total_reais"] < -0.005
    return df


_SOMAVEIS = [
    "demanda_real",
    *(f"{m}_{r}" for r in METODOS_COMPARACAO for m in (
        "erro_abs", "erro", "dias_ruptura", "unidades_perdidas", "venda_perdida_reais", "faturamento_perdido_reais",
        "capital_imobilizado_medio_reais", "excesso_medio_reais", "custo_capital_reais", "custo_total_reais",
    )),
]


def _agregar(por_sku: pd.DataFrame, chave: pd.Series) -> pd.DataFrame:
    """Soma as métricas aditivas e recalcula WAPE/viés a partir das somas
    (média de WAPEs por SKU daria o mesmo peso a um SKU de 1 unidade e a
    um de 1.000)."""
    g = por_sku.groupby(chave)
    agregado = g[_SOMAVEIS].sum()
    agregado["n_skus"] = g.size()
    agregado["n_skus_piorou"] = g["piorou"].sum().astype(int)
    for r in METODOS_COMPARACAO:
        real = agregado["demanda_real"]
        agregado[f"wape_{r}"] = np.where(real > 0, agregado[f"erro_abs_{r}"] / real.where(real > 0, 1), np.nan)
        agregado[f"vies_{r}"] = np.where(real > 0, agregado[f"erro_{r}"] / real.where(real > 0, 1), np.nan)
    agregado = _adicionar_diferencas(agregado)
    agregado.index.name = "grupo"
    return agregado.reset_index()


def _premissas_comparacao(n_origens, passo, taxa, demanda_informada, promocoes_do_periodo) -> list[str]:
    premissas = [
        f"Janela deslizante: {n_origens} origens, uma a cada {passo} dias. Em cada origem, os dois "
        "métodos recalculam ponto de pedido, estoque de segurança e demanda do horizonte de "
        "reposição usando SOMENTE vendas anteriores à origem (sem vazamento do futuro).",
        "Os dois métodos operam a MESMA política de reposição (a de analysis.analisar_skus: "
        "pede quando a posição de estoque — em mãos + em trânsito — chega ao ponto de pedido, "
        "respeitando o MOQ; a compra chega após o lead time do fornecedor), a partir do MESMO "
        "estoque inicial (demanda real média × (lead time + 14 dias)). Só muda a estimativa de demanda.",
        "Baseline = média móvel ponderada 7/14/30 dias (Fase 1); previsão = src/forecast.py.",
        "Venda perdida (R$) = unidades não atendidas × margem estimada por unidade (lucro não "
        "realizado, não o faturamento); o faturamento perdido aparece à parte.",
        f"Custo do capital imobilizado = estoque médio × custo unitário × {taxa * 100:.1f}% ao mês "
        "(custo de capital/armazenagem/obsolescência — premissa ajustável).",
        "Métrica de negócio que decide a aprovação: custo total = venda perdida + custo do capital "
        "imobilizado. A previsão só é APROVADA se o custo total dela for menor que o do baseline.",
        f"Excesso = estoque acima de {LIMIAR_EXCESSO_DIAS} dias da demanda real média do período, "
        "valorizado ao custo (média diária).",
        "Erro de previsão (WAPE e viés) medido em blocos semanais: soma prevista na origem para os "
        "7 dias seguintes × soma real desses dias. Viés positivo = superestimou.",
        "Os parâmetros dos fornecedores (lead time, MOQ, custo) são os atuais, aplicados a todo o período.",
    ]
    if demanda_informada:
        premissas.append("Demanda real informada (dados sintéticos): inclui a demanda dos dias de ruptura.")
    else:
        premissas.append(
            "Demanda real aproximada pelas vendas registradas: em dia de ruptura a demanda verdadeira "
            "era maior (subestima a venda perdida dos dois métodos); esses dias ficam fora do erro de previsão."
        )
    if promocoes_do_periodo:
        premissas.append(
            "Promoções registradas na coluna em_promocao são tratadas como planejadas e informadas pelo "
            "comprador antes de cada origem — só a previsão consegue usá-las; a média móvel não tem como."
        )
    return premissas
