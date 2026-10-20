"""
Previsão de demanda diária por SKU (Fase 2 do Alfred).

*** IMPORTANTE *** (mesmo princípio de `analysis.py`): toda conta aqui é
Python determinístico (numpy/pandas), testado. A IA nunca calcula nem
ajusta um número de previsão — só recebe a previsão pronta e a
justificativa já escrita com os números usados (ver `justificativa`).

Sem dependências novas: tudo é implementado sobre numpy/pandas (scipy +
statsmodels somariam ~154 MB ao bundle serverless — ver README, "Previsão
de demanda").

Desempenho: todas as etapas trabalham sobre uma matriz SKU × dia
(`_matriz_diaria`) com operações vetorizadas — nunca um loop Python por SKU
sobre o histórico. É o que mantém 3.000 SKUs dentro da meta de 5 segundos.

Componentes (cada um documentado na sua função):
- demanda base robusta, com dias de ruptura tratados como dado CENSURADO
  (fora da conta, não como demanda zero) e corte de outliers altos;
- tendência recente (últimas 4 semanas × 4 anteriores), amortecida e com
  teto, para nunca extrapolar crescimento/queda indefinidamente.

Vazamento temporal: `prever_demanda` só enxerga linhas com
`data < hoje` — qualquer dado de `hoje` em diante é descartado antes de
qualquer conta (ver teste `test_previsao_ignora_dados_futuros`).
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

VERSAO_METODO_PREVISAO = "previsao-v1"

# Histórico máximo considerado (2 anos: suficiente para sazonalidade anual
# com comparação ano contra ano, sem custo de memória relevante para 3.000
# SKUs — 3.000 × 730 floats ≈ 17 MB).
HISTORICO_MAXIMO_DIAS = 730

# Janelas candidatas para a demanda base, da mais recente para a mais longa:
# usa a menor que tenha pelo menos `MINIMO_DIAS_VALIDOS_BASE` dias válidos
# (não censurados). Mais recente = reage mais rápido a mudança de patamar;
# mais longa = só quando a recente tem dado de menos (ex.: muita ruptura).
JANELAS_BASE_DIAS = (28, 56, 112)
MINIMO_DIAS_VALIDOS_BASE = 14

# Corte de outlier ALTO (pico pontual: venda atacado, erro de digitação,
# viralização de um dia): mediana + K × escala, onde escala =
# max(1,4826 × MAD, √mediana). O piso √mediana é o desvio-padrão de uma
# Poisson com essa média — sem ele, um SKU que vende quase sempre a mesma
# quantidade (MAD = 0) teria qualquer dia ligeiramente acima classificado
# como outlier. Só corta para cima: dia de venda baixa/zero (não censurado)
# é demanda real e fica na conta.
K_OUTLIER_MAD = 3.5

# Heurística de ruptura (aprovada no plano da Fase 2): quando vendas.csv não
# traz a coluna `em_ruptura`, uma sequência FINAL de dias sem venda num SKU
# com estoque atual zerado é tratada como censurada se for improvável para
# o giro do SKU: P(zero vendas em k dias | Poisson(λ)) = exp(-λk) < limiar.
LIMIAR_PROBABILIDADE_RUPTURA_INFERIDA = 0.01
JANELA_GIRO_RUPTURA_INFERIDA_DIAS = 56

# Tendência: razão r = média das últimas 4 semanas / média das 4 anteriores
# (blocos de semanas inteiras, então o padrão semanal não distorce a razão).
# Só é aplicada com dado suficiente nos dois blocos — senão é ruído.
JANELA_TENDENCIA_DIAS = 28
MINIMO_DIAS_VALIDOS_TENDENCIA = 14
MINIMO_UNIDADES_TENDENCIA = 20
# A taxa diária implícita em r é amortecida a cada dia do horizonte (fator
# 0,98/dia: o efeito acumulado converge para ~49 dias de crescimento, nunca
# cresce para sempre) e o fator final fica sempre entre 0,70 e 1,30 da base.
AMORTECIMENTO_TENDENCIA_DIARIO = 0.98
LIMITES_FATOR_TENDENCIA = (0.70, 1.30)


@dataclass
class ResultadoPrevisao:
    """Previsão para um conjunto de SKUs a partir de `hoje` (exclusive no
    histórico, inclusive na previsão: `diaria[:, 0]` é a previsão de `hoje`).

    `detalhes` tem uma linha por SKU (mesma ordem de `skus`) com todos os
    números intermediários usados — é dali que sai a justificativa."""

    skus: pd.Index
    hoje: pd.Timestamp
    diaria: np.ndarray  # n_skus × horizonte_dias
    detalhes: pd.DataFrame
    premissas: list[str] = field(default_factory=list)

    @property
    def horizonte_dias(self) -> int:
        return int(self.diaria.shape[1])

    def soma(self, dias: np.ndarray | int) -> np.ndarray:
        """Demanda prevista acumulada nos primeiros `dias` dias, por SKU
        (`dias` pode ser um inteiro ou um array com um valor por SKU).
        Dias além do horizonte calculado repetem a média diária do último
        bloco de 7 dias — nunca uma extrapolação de tendência."""
        n = len(self.skus)
        dias_arr = np.broadcast_to(np.asarray(dias, dtype=float), (n,)).copy()
        dias_arr = np.clip(dias_arr, 0, None)
        H = self.horizonte_dias
        if n == 0:
            return np.zeros(0)
        if H == 0:
            return np.zeros(n)
        acumulado = np.concatenate([np.zeros((n, 1)), np.cumsum(self.diaria, axis=1)], axis=1)
        inteiros = np.minimum(np.floor(dias_arr).astype(int), H)
        resultado = acumulado[np.arange(n), inteiros]
        media_cauda = self.diaria[:, -min(7, H):].mean(axis=1)
        fracao_ou_excesso = dias_arr - inteiros  # parte fracionária e/ou dias além de H
        proximo_dia = np.where(
            inteiros < H, self.diaria[np.arange(n), np.minimum(inteiros, H - 1)], media_cauda
        )
        # Dentro do horizonte, a parte fracionária usa a previsão do próprio
        # dia seguinte; além dele, cada dia extra vale a média da cauda.
        extra = np.where(
            inteiros < H,
            fracao_ou_excesso * proximo_dia,
            fracao_ou_excesso * media_cauda,
        )
        return resultado + extra


@dataclass
class _Historico:
    """Matrizes SKU × dia do histórico (todas com o mesmo shape)."""

    inicio: pd.Timestamp
    Y: np.ndarray  # demanda (unidades vendidas) por dia
    existe: np.ndarray  # bool: o SKU já existia nesse dia (>= primeira linha de venda)
    ruptura_informada: np.ndarray  # bool: em_ruptura=True em alguma linha do dia


def _matriz_diaria(vendas: pd.DataFrame, skus: pd.Index, inicio: pd.Timestamp, n_dias: int) -> _Historico:
    """Monta as matrizes SKU × dia com `np.add.at` (uma passada sobre as
    linhas de venda, sem groupby/pivot por SKU)."""
    n = len(skus)
    Y = np.zeros((n, n_dias))
    tem_linha = np.zeros((n, n_dias), dtype=bool)
    ruptura = np.zeros((n, n_dias), dtype=bool)
    if n == 0 or n_dias == 0 or vendas.empty:
        return _Historico(inicio, Y, np.zeros((n, n_dias), dtype=bool), ruptura)

    idx_sku = skus.get_indexer(vendas["sku"])
    idx_dia = (vendas["data"].dt.normalize() - inicio).dt.days.to_numpy()
    ok = (idx_sku >= 0) & (idx_dia >= 0) & (idx_dia < n_dias)
    i, d = idx_sku[ok], idx_dia[ok]

    np.add.at(Y, (i, d), vendas["quantidade"].to_numpy(dtype=float)[ok])
    tem_linha[i, d] = True
    if "em_ruptura" in vendas.columns:
        flag = vendas["em_ruptura"].fillna(False).to_numpy(dtype=bool)[ok]
        ruptura[i[flag], d[flag]] = True

    # "Existe" a partir da primeira linha de venda do SKU (mesmo que de
    # quantidade 0): dias ANTES do lançamento não são demanda zero, são
    # dias em que o produto não estava à venda.
    primeira = np.where(tem_linha.any(axis=1), tem_linha.argmax(axis=1), n_dias)
    existe = np.arange(n_dias)[None, :] >= primeira[:, None]
    return _Historico(inicio, Y, existe, ruptura)


def _inferir_ruptura_final(
    Y: np.ndarray, validos: np.ndarray, estoque_atual: np.ndarray | None
) -> np.ndarray:
    """Heurística de ruptura (ver `LIMIAR_PROBABILIDADE_RUPTURA_INFERIDA`):
    devolve a máscara SKU × dia dos dias inferidos como censurados. Só olha
    a sequência FINAL de zeros, e só para SKUs com estoque atual <= 0 — uma
    sequência de zeros no meio do histórico pode ser queda real de demanda
    (e o sistema não tem histórico diário de estoque para distinguir), então
    nunca é inferida como ruptura; para isso existe a coluna `em_ruptura`."""
    n, T = Y.shape
    inferida = np.zeros((n, T), dtype=bool)
    if estoque_atual is None or T == 0:
        return inferida

    vendeu = (Y > 0) & validos
    ultimo_dia_com_venda = np.where(vendeu.any(axis=1), T - 1 - np.argmax(vendeu[:, ::-1], axis=1), -1)
    k = T - 1 - ultimo_dia_com_venda  # tamanho da sequência final sem venda
    candidatos = (estoque_atual <= 0) & (ultimo_dia_com_venda >= 0) & (k >= 1)
    if not candidatos.any():
        return inferida

    colunas = np.arange(T)[None, :]
    inicio_giro = (ultimo_dia_com_venda + 1 - JANELA_GIRO_RUPTURA_INFERIDA_DIAS)[:, None]
    janela_giro = validos & (colunas >= inicio_giro) & (colunas <= ultimo_dia_com_venda[:, None])
    dias_giro = janela_giro.sum(axis=1)
    giro = np.divide((Y * janela_giro).sum(axis=1), dias_giro, out=np.zeros(n), where=dias_giro > 0)
    improvavel = np.exp(-giro * k) < LIMIAR_PROBABILIDADE_RUPTURA_INFERIDA

    marcar = candidatos & improvavel
    inferida[marcar] = colunas[0] > ultimo_dia_com_venda[marcar, None]
    return inferida


def _sem_outliers_altos(Z: np.ndarray, na_janela: np.ndarray) -> np.ndarray:
    """Máscara dos dias de `na_janela` que NÃO são outlier alto (ver
    `K_OUTLIER_MAD`), calculando mediana/MAD só sobre `na_janela`."""
    valores = np.where(na_janela, Z, np.nan)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # linha toda NaN (SKU sem dia válido)
        mediana = np.nanmedian(valores, axis=1)
        mad = np.nanmedian(np.abs(valores - mediana[:, None]), axis=1)
    escala = np.maximum(1.4826 * np.nan_to_num(mad), np.sqrt(np.clip(np.nan_to_num(mediana), 0, None)))
    escala = np.maximum(escala, 1e-9)
    corte = mediana + K_OUTLIER_MAD * escala
    return na_janela & ~(Z > corte[:, None])


def _media_robusta(Z: np.ndarray, validos: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Demanda base por SKU: média dos dias válidos da janela escolhida
    (ver `JANELAS_BASE_DIAS`) depois de cortar os outliers altos (ver
    `K_OUTLIER_MAD`). Devolve (base, janela_usada_dias, dias_usados,
    outliers_removidos). Base é NaN quando o SKU não tem nenhum dia válido."""
    n, T = Z.shape
    maior_janela = min(max(JANELAS_BASE_DIAS), T)
    if n == 0 or T == 0:
        vazio = np.zeros(n)
        return np.full(n, np.nan), vazio.astype(int), vazio.astype(int), vazio.astype(int)

    Zr = Z[:, T - maior_janela :]
    Vr = validos[:, T - maior_janela :]
    posicao = np.arange(maior_janela)[None, :]

    janela = np.full(n, maior_janela)
    for w in sorted(JANELAS_BASE_DIAS, reverse=True):
        w = min(w, maior_janela)
        suficientes = Vr[:, maior_janela - w :].sum(axis=1) >= MINIMO_DIAS_VALIDOS_BASE
        janela = np.where(suficientes, w, janela)

    na_janela = Vr & (posicao >= (maior_janela - janela)[:, None])
    usados = _sem_outliers_altos(Zr, na_janela)
    outlier = na_janela & ~usados

    dias_usados = usados.sum(axis=1)
    base = np.divide(
        np.where(usados, Zr, 0.0).sum(axis=1), dias_usados, out=np.full(n, np.nan), where=dias_usados > 0
    )
    return base, janela, dias_usados, outlier.sum(axis=1)


def _razao_tendencia(Z: np.ndarray, validos: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Razão r = média(últimos 28 dias) / média(28 dias anteriores), por SKU,
    sobre dias válidos e sem outliers altos. Devolve (r, aplicada); r = 1
    onde a tendência não se aplica (dado insuficiente em algum bloco)."""
    n, T = Z.shape
    w = JANELA_TENDENCIA_DIAS
    r = np.ones(n)
    if T < 2 * w or n == 0:
        return r, np.zeros(n, dtype=bool)
    Zr, Vr = Z[:, -2 * w :], validos[:, -2 * w :]
    usados = _sem_outliers_altos(Zr, Vr)
    anterior, recente = usados[:, :w], usados[:, w:]
    n_ant, n_rec = anterior.sum(axis=1), recente.sum(axis=1)
    soma_ant = np.where(anterior, Zr[:, :w], 0.0).sum(axis=1)
    soma_rec = np.where(recente, Zr[:, w:], 0.0).sum(axis=1)
    aplicada = (
        (n_ant >= MINIMO_DIAS_VALIDOS_TENDENCIA)
        & (n_rec >= MINIMO_DIAS_VALIDOS_TENDENCIA)
        & (soma_ant + soma_rec >= MINIMO_UNIDADES_TENDENCIA)
        & (soma_ant > 0)
    )
    media_ant = np.divide(soma_ant, n_ant, out=np.ones(n), where=n_ant > 0)
    media_rec = np.divide(soma_rec, n_rec, out=np.ones(n), where=n_rec > 0)
    r = np.where(aplicada, np.divide(media_rec, media_ant, out=np.ones(n), where=media_ant > 0), 1.0)
    return r, aplicada


def _fator_tendencia(r: np.ndarray, janela_base: np.ndarray, horizonte_dias: int) -> np.ndarray:
    """Fator de tendência SKU × dia do horizonte. A base é a média de uma
    janela centrada (janela+1)/2 dias atrás; o fator leva o nível desse
    centro até cada dia previsto com a taxa diária g = ln(r)/28, amortecida
    (`AMORTECIMENTO_TENDENCIA_DIARIO`) e limitada (`LIMITES_FATOR_TENDENCIA`)."""
    g = np.log(np.clip(r, 1e-6, None)) / JANELA_TENDENCIA_DIAS
    phi = AMORTECIMENTO_TENDENCIA_DIARIO
    h = np.arange(horizonte_dias)
    dias_amortecidos = phi * (1 - phi ** (h + 1)) / (1 - phi)  # ≈ h+1 no começo, converge para ~49
    distancia = (janela_base[:, None] + 1) / 2 + dias_amortecidos[None, :]
    fator = np.exp(g[:, None] * distancia)
    return np.clip(fator, *LIMITES_FATOR_TENDENCIA)


def _formatar_numero(valor: float, casas: int = 1) -> str:
    """Número no formato brasileiro (vírgula decimal), para a justificativa."""
    return f"{valor:.{casas}f}".replace(".", ",")


def prever_demanda(
    vendas: pd.DataFrame,
    hoje: pd.Timestamp,
    skus: list[str] | pd.Index | None = None,
    horizonte_dias: int = 90,
    estoque_atual: dict[str, float] | None = None,
) -> ResultadoPrevisao:
    """Previsão diária de demanda por SKU para `horizonte_dias` dias a
    partir de `hoje`, usando SOMENTE vendas com `data < hoje`.

    `skus`: SKUs a prever (padrão: todos de `vendas`). SKU sem nenhuma venda
    sai com previsão 0 e método "sem_historico".
    `estoque_atual`: opcional, usado só pela heurística de ruptura final
    (ver `_inferir_ruptura_final`). Em backtest (origem no passado) não se
    passa: o estoque atual não é o estoque daquela data."""
    hoje = pd.Timestamp(hoje).normalize()
    vendas = vendas.loc[vendas["data"] < hoje]  # nunca enxerga o futuro
    skus_idx = pd.Index(sorted(vendas["sku"].unique()) if skus is None else list(skus), dtype="object")
    n = len(skus_idx)
    horizonte_dias = max(int(horizonte_dias), 1)

    if vendas.empty:
        inicio = hoje
        T = 0
    else:
        inicio = max(vendas["data"].min().normalize(), hoje - pd.Timedelta(days=HISTORICO_MAXIMO_DIAS))
        T = int((hoje - inicio).days)
    hist = _matriz_diaria(vendas, skus_idx, inicio, T)

    estoque_arr = None
    if estoque_atual is not None:
        estoque_arr = np.array([float(estoque_atual.get(s, np.inf)) for s in skus_idx])

    ruptura_inferida = _inferir_ruptura_final(hist.Y, hist.existe & ~hist.ruptura_informada, estoque_arr)
    censurado = hist.ruptura_informada | ruptura_inferida
    validos = hist.existe & ~censurado

    base, janela, dias_usados, outliers = _media_robusta(hist.Y, validos)
    sem_historico = np.isnan(base)
    nivel = np.where(sem_historico, 0.0, base)

    razao_tendencia, tendencia_aplicada = _razao_tendencia(hist.Y, validos)
    fator_tendencia = _fator_tendencia(razao_tendencia, janela, horizonte_dias)

    diaria = nivel[:, None] * fator_tendencia

    detalhes = pd.DataFrame(
        {
            "sku": skus_idx,
            "metodo": np.where(sem_historico, "sem_historico", "media_robusta"),
            "demanda_base": nivel,
            "janela_base_dias": janela,
            "dias_usados_base": dias_usados,
            "outliers_removidos": outliers,
            "tendencia_razao_28d": razao_tendencia,
            "tendencia_aplicada": tendencia_aplicada,
            "fator_tendencia_inicio": fator_tendencia[:, 0],
            "fator_tendencia_fim": fator_tendencia[:, -1],
            "dias_ruptura_informados": (hist.ruptura_informada & hist.existe).sum(axis=1),
            "dias_ruptura_inferidos": ruptura_inferida.sum(axis=1),
            "dias_historico": hist.existe.sum(axis=1),
        }
    )
    premissas = [
        "Dias de ruptura (coluna em_ruptura, ou sequência final de dias sem venda "
        "improvável para o giro do SKU com estoque atual zerado) ficam FORA da "
        "conta da demanda base — não são tratados como demanda zero.",
        "Dias antes da primeira venda registrada do SKU não contam como demanda zero.",
        f"Picos isolados acima de mediana + {_formatar_numero(K_OUTLIER_MAD)}× a dispersão "
        "robusta são removidos da demanda base.",
        "Tendência: média das últimas 4 semanas ÷ 4 semanas anteriores, amortecida dia a "
        f"dia e limitada a {_formatar_numero(LIMITES_FATOR_TENDENCIA[0], 2)}–"
        f"{_formatar_numero(LIMITES_FATOR_TENDENCIA[1], 2)}× a demanda base; só aplicada com "
        f"pelo menos {MINIMO_DIAS_VALIDOS_TENDENCIA} dias válidos em cada bloco.",
    ]
    return ResultadoPrevisao(skus=skus_idx, hoje=hoje, diaria=diaria, detalhes=detalhes, premissas=premissas)
