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
  teto, para nunca extrapolar crescimento/queda indefinidamente;
- sazonalidade semanal (dia da semana) e anual (mês), calculadas do próprio
  histórico; SKU com pouco volume herda (por encolhimento ponderado pelo
  volume, não por troca brusca) o fator da categoria, e a categoria o da
  loja. Sazonalidade anual só existe com >= 12 meses de histórico;
- calendário comercial configurável (`config/calendario_comercial.json`,
  ver `calendario_comercial.py`): o efeito de cada data é MEDIDO nas
  ocorrências passadas (categoria, ou loja quando a categoria tem pouco
  volume); sem ocorrência no histórico, só se aplica um fator informado
  pelo cliente no arquivo — nunca um efeito suposto.

Vazamento temporal: `prever_demanda` só enxerga linhas com
`data < hoje` — qualquer dado de `hoje` em diante é descartado antes de
qualquer conta (ver teste `test_previsao_ignora_dados_futuros`).
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from calendario_comercial import DataComercial, carregar_calendario

VERSAO_METODO_PREVISAO = "previsao-v1"

# Histórico máximo considerado: 2 anos (sazonalidade anual com comparação
# ano contra ano) + ~70 dias de folga, para que a data comercial de dois
# anos atrás ainda tenha os 28 dias de referência anteriores a ela dentro
# do histórico (ex.: hoje = 1º/nov, Black Friday de 2 anos atrás). Custo de
# memória irrelevante: 3.000 SKUs × 800 dias ≈ 19 MB de float64.
HISTORICO_MAXIMO_DIAS = 800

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


# Sazonalidade semanal: últimas 16 semanas. Peso do próprio SKU =
# u / (u + K), u = unidades vendidas na janela — um SKU de 1 unidade/dia
# (u ≈ 112) fica com ~half do fator próprio e ~half do herdado.
JANELA_SAZONAL_SEMANAL_DIAS = 112
MINIMO_DIAS_POR_DIA_DA_SEMANA = 2
K_ENCOLHIMENTO_SEMANAL_SKU = 100.0
K_ENCOLHIMENTO_SEMANAL_CATEGORIA = 300.0

# Sazonalidade anual (por mês): exige que o histórico do nível (SKU,
# categoria ou loja) cubra >= 365 dias e tenha >= 7 dias válidos em cada um
# dos 12 meses. Com >= 730 dias, remove antes a tendência ano contra ano
# (que não é afetada pela sazonalidade, ao contrário de uma reta ajustada
# sobre um único ano — com só 12 meses, tendência e sazonalidade não são
# separáveis, então o fator mensal é calculado sem remover tendência).
MINIMO_DIAS_SAZONAL_ANUAL = 365
MINIMO_DIAS_POR_MES = 7
K_ENCOLHIMENTO_ANUAL_SKU = 365.0
K_ENCOLHIMENTO_ANUAL_CATEGORIA = 1000.0
LIMITES_FATOR_SAZONAL = (0.2, 5.0)

# Datas comerciais: efeito = média (dessazonalizada) na janela da data ÷
# média dos 28 dias anteriores à janela (sem outras datas comerciais), no
# agregado normalizado da categoria ou da loja. Efeito por SKU isolado não é
# medido (uma ocorrência por ano por SKU é ruído demais).
JANELA_REFERENCIA_EVENTO_DIAS = 28
MINIMO_DIAS_REFERENCIA_EVENTO = 14
MINIMO_UNIDADES_EVENTO_CATEGORIA = 50.0  # abaixo disso (na referência), usa a loja
LIMITES_FATOR_EVENTO = (0.3, 5.0)

NOME_LOJA = "loja (todos os SKUs)"
DIAS_DA_SEMANA_PT = ("segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo")
MESES_PT = (
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
)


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
    # Fatores finais (já combinados com a herança) usados em cada SKU.
    fatores_semanais: np.ndarray | None = None  # n × 7 (segunda=0)
    fatores_anuais: np.ndarray | None = None  # n × 12 (janeiro=0)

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


def _por_categoria(valores_por_dia: np.ndarray, categoria_por_dia: np.ndarray, n_categorias: int):
    """(X @ one-hot): soma por categoria de dia (dia da semana ou mês)."""
    onehot = np.zeros((len(categoria_por_dia), n_categorias))
    onehot[np.arange(len(categoria_por_dia)), categoria_por_dia] = 1.0
    return valores_por_dia @ onehot


def _fatores_semanais(X: np.ndarray, V: np.ndarray, dia_semana: np.ndarray):
    """Fator por dia da semana de cada linha de X (SKU ou grupo) nas últimas
    `JANELA_SAZONAL_SEMANAL_DIAS`: média do dia ÷ média das 7 médias, sem
    os outliers altos (um pico isolado numa terça não pode virar "terça
    vende mais"). Devolve (fatores n×7, calculavel, unidades_na_janela)."""
    n, T = X.shape
    w = min(JANELA_SAZONAL_SEMANAL_DIAS, T)
    Xr, dr = X[:, T - w :], dia_semana[T - w :]
    Vr = _sem_outliers_altos(Xr, V[:, T - w :])
    soma = _por_categoria(np.where(Vr, Xr, 0.0), dr, 7)
    contagem = _por_categoria(Vr.astype(float), dr, 7)
    medias = np.divide(soma, contagem, out=np.zeros_like(soma), where=contagem > 0)
    media_geral = medias.mean(axis=1)
    calculavel = (contagem >= MINIMO_DIAS_POR_DIA_DA_SEMANA).all(axis=1) & (media_geral > 0)
    fatores = np.divide(medias, media_geral[:, None], out=np.ones_like(medias), where=calculavel[:, None])
    fatores = np.where(calculavel[:, None], np.clip(fatores, *LIMITES_FATOR_SAZONAL), 1.0)
    return fatores, calculavel, soma.sum(axis=1)


def _fatores_anuais(X: np.ndarray, V: np.ndarray, mes: np.ndarray):
    """Fator por mês de cada linha de X (já sem o efeito do dia da semana).
    Ver `MINIMO_DIAS_SAZONAL_ANUAL`. Devolve (fatores n×12, calculavel,
    unidades nos últimos 365 dias)."""
    n, T = X.shape
    fatores = np.ones((n, 12))
    if T < MINIMO_DIAS_SAZONAL_ANUAL or n == 0:
        return fatores, np.zeros(n, dtype=bool), np.zeros(n)

    colunas = np.arange(T)
    primeiro_valido = np.where(V.any(axis=1), V.argmax(axis=1), T)
    cobertura = T - primeiro_valido

    # Tendência ano contra ano (só com 2 anos): g = ln(média último ano ÷
    # média do ano anterior) / 365, removida antes de medir o mês.
    Xd = X.copy()
    if T >= 2 * MINIMO_DIAS_SAZONAL_ANUAL:
        ultimo = V & (colunas >= T - 365)
        anterior = V & (colunas >= T - 730) & (colunas < T - 365)
        m1 = np.divide(np.where(ultimo, X, 0).sum(1), ultimo.sum(1), out=np.zeros(n), where=ultimo.sum(1) > 0)
        m0 = np.divide(
            np.where(anterior, X, 0).sum(1), anterior.sum(1), out=np.zeros(n), where=anterior.sum(1) > 0
        )
        tem_dois_anos = (cobertura >= 730) & (m0 > 0) & (m1 > 0)
        g = np.where(tem_dois_anos, np.log(np.clip(m1, 1e-9, None) / np.clip(m0, 1e-9, None)) / 365, 0.0)
        Xd = X * np.exp(-g[:, None] * (colunas[None, :] - (T - 1)))

    soma = _por_categoria(np.where(V, Xd, 0.0), mes, 12)
    contagem = _por_categoria(V.astype(float), mes, 12)
    medias = np.divide(soma, contagem, out=np.zeros_like(soma), where=contagem > 0)
    media_geral = medias.mean(axis=1)
    calculavel = (
        (cobertura >= MINIMO_DIAS_SAZONAL_ANUAL)
        & (contagem >= MINIMO_DIAS_POR_MES).all(axis=1)
        & (media_geral > 0)
    )
    fatores = np.divide(medias, media_geral[:, None], out=np.ones_like(medias), where=calculavel[:, None])
    fatores = np.where(calculavel[:, None], np.clip(fatores, *LIMITES_FATOR_SAZONAL), 1.0)
    unidades = np.where(V & (colunas >= T - 365), X, 0.0).sum(axis=1)
    return fatores, calculavel, unidades


def _herdar(proprio, calculavel, unidades, do_pai, k):
    """Encolhimento: proprio·p + pai·(1−p), p = u/(u+K) quando o fator
    próprio é calculável (senão p = 0, herda tudo). Devolve (fator, p)."""
    p = np.where(calculavel, unidades / (unidades + k), 0.0)
    return proprio * p[:, None] + do_pai * (1 - p[:, None]), p


@dataclass
class _Sazonalidade:
    semanal: np.ndarray  # n × 7
    anual: np.ndarray  # n × 12
    peso_sku_semanal: np.ndarray
    peso_sku_anual: np.ndarray
    pai_semanal: list[str]  # nome do nível herdado por SKU (categoria ou loja)
    pai_anual: list[str]
    anual_calculada: np.ndarray  # bool: algum nível (SKU/categoria/loja) tinha >= 12 meses
    # Níveis agregados (categorias + loja, nessa ordem; a loja é o último).
    grupos: list[str] = field(default_factory=list)
    grupo_sku: np.ndarray | None = None  # índice em `grupos` da categoria de cada SKU (ou da loja)
    agregado: np.ndarray | None = None  # grupos × dias, demanda normalizada
    agregado_valido: np.ndarray | None = None
    agregado_unidades: np.ndarray | None = None  # grupos × dias, unidades reais
    semanal_grupo: np.ndarray | None = None
    anual_grupo: np.ndarray | None = None


def _sazonalidade(
    Y: np.ndarray,
    validos: np.ndarray,
    categoria_sku: list,
    dia_semana: np.ndarray,
    mes: np.ndarray,
    excluir_dias: np.ndarray | None = None,
) -> _Sazonalidade:
    """Calcula os fatores semanal e anual em três níveis — SKU, categoria,
    loja — e combina por encolhimento (ver `_herdar`).

    Os níveis agregados somam a demanda NORMALIZADA de cada SKU (vendas do
    dia ÷ média histórica do SKU), só nos dias válidos dele: assim um SKU em
    ruptura ou ainda não lançado não "derruba" o agregado daquele dia, e o
    fator do agregado é uma média de padrões, não só o padrão do maior SKU.

    `excluir_dias` (bool por dia): dias de data comercial, que ficam fora da
    ESTIMATIVA dos fatores (a Black Friday não pode inflar "novembro" nem
    "sexta-feira") mas continuam no agregado devolvido, onde o efeito da
    própria data é medido (`_fatores_eventos`)."""
    n, T = Y.shape
    if excluir_dias is None:
        excluir_dias = np.zeros(T, dtype=bool)
    estimar = validos & ~excluir_dias[None, :]
    nomes_categoria = sorted({c for c in categoria_sku if isinstance(c, str)})
    grupos = nomes_categoria + [NOME_LOJA]
    indice_loja = len(grupos) - 1
    grupo_sku = np.array(
        [nomes_categoria.index(c) if isinstance(c, str) else indice_loja for c in categoria_sku], dtype=int
    )

    dias_validos = estimar.sum(axis=1)
    nivel_hist = np.divide(np.where(estimar, Y, 0).sum(1), dias_validos, out=np.zeros(n), where=dias_validos > 0)
    contribui = validos & (nivel_hist[:, None] > 0)

    pertence = np.zeros((len(grupos), n))
    if n:
        pertence[grupo_sku, np.arange(n)] = 1.0
        pertence[indice_loja, :] = 1.0  # a loja agrega todos os SKUs
    soma_y = pertence @ np.where(contribui, Y, 0.0)
    soma_nivel = pertence @ np.where(contribui, nivel_hist[:, None], 0.0)
    G = np.divide(soma_y, soma_nivel, out=np.zeros_like(soma_y), where=soma_nivel > 0)
    VG = soma_nivel > 0
    VG_estimar = VG & ~excluir_dias[None, :]
    unidades_grupo_fator = pertence @ np.where(contribui, Y, 0.0)  # volume real, para o encolhimento

    # --- Semanal ---
    ws_g, ok_g, _ = _fatores_semanais(G, VG_estimar, dia_semana)
    janela = min(JANELA_SAZONAL_SEMANAL_DIAS, T)
    u_g = unidades_grupo_fator[:, T - janela :].sum(axis=1) if T else np.zeros(len(grupos))
    ws_loja = ws_g[indice_loja] if ok_g[indice_loja] else np.ones(7)
    ws_cat, _ = _herdar(ws_g, ok_g, u_g, ws_loja[None, :], K_ENCOLHIMENTO_SEMANAL_CATEGORIA)
    ws_cat[indice_loja] = ws_loja
    ws_sku, ok_sku, u_sku = _fatores_semanais(Y, estimar, dia_semana)
    semanal, p_sem = _herdar(ws_sku, ok_sku, u_sku, ws_cat[grupo_sku], K_ENCOLHIMENTO_SEMANAL_SKU)

    # --- Anual (sobre a série já sem o efeito do dia da semana) ---
    wg_por_dia = ws_cat[:, dia_semana] if T else np.ones((len(grupos), 0))
    a_g, okA_g, uA_g = _fatores_anuais(G / np.where(wg_por_dia > 0, wg_por_dia, 1.0), VG_estimar, mes)
    a_loja = a_g[indice_loja] if okA_g[indice_loja] else np.ones(12)
    a_cat, _ = _herdar(a_g, okA_g, uA_g, a_loja[None, :], K_ENCOLHIMENTO_ANUAL_CATEGORIA)
    a_cat[indice_loja] = a_loja
    ws_por_dia = semanal[:, dia_semana] if T else np.ones((n, 0))
    a_sku, okA_sku, uA_sku = _fatores_anuais(Y / np.where(ws_por_dia > 0, ws_por_dia, 1.0), estimar, mes)
    anual, p_anual = _herdar(a_sku, okA_sku, uA_sku, a_cat[grupo_sku], K_ENCOLHIMENTO_ANUAL_SKU)
    anual_cat_ok = (okA_g | okA_g[indice_loja])[grupo_sku]

    pai = [grupos[g] for g in grupo_sku]
    return _Sazonalidade(
        semanal=semanal,
        anual=anual,
        peso_sku_semanal=p_sem,
        peso_sku_anual=p_anual,
        pai_semanal=pai,
        pai_anual=pai,
        anual_calculada=okA_sku | anual_cat_ok,
        grupos=grupos,
        grupo_sku=grupo_sku,
        agregado=G,
        agregado_valido=VG,
        agregado_unidades=unidades_grupo_fator,
        semanal_grupo=ws_cat,
        anual_grupo=a_cat,
    )


def _mascara_janelas(datas: pd.DatetimeIndex, calendario: list[DataComercial]) -> np.ndarray:
    """Matriz evento × dia: True onde o dia cai na janela de alguma
    ocorrência do evento."""
    mascara = np.zeros((len(calendario), len(datas)), dtype=bool)
    if len(datas) == 0:
        return mascara
    for e, data_comercial in enumerate(calendario):
        for _, ini, fim in data_comercial.janelas(datas[0], datas[-1]):
            mascara[e] |= (datas >= ini) & (datas <= fim)
    return mascara


def _fatores_eventos(
    saz: _Sazonalidade, calendario: list[DataComercial], datas_hist: pd.DatetimeIndex, em_evento: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Efeito medido de cada data comercial em cada nível agregado.
    Devolve (fator grupos×eventos, n_ocorrencias_medidas grupos×eventos,
    unidades_referencia grupos×eventos)."""
    n_grupos, n_eventos = len(saz.grupos), len(calendario)
    soma_fatores = np.zeros((n_grupos, n_eventos))
    ocorrencias = np.zeros((n_grupos, n_eventos), dtype=int)
    unidades_ref = np.zeros((n_grupos, n_eventos))
    T = len(datas_hist)
    if T == 0 or n_eventos == 0:
        return np.ones((n_grupos, n_eventos)), ocorrencias, unidades_ref

    sazonal_por_dia = saz.semanal_grupo[:, datas_hist.dayofweek] * saz.anual_grupo[:, datas_hist.month - 1]
    Gd = saz.agregado / np.where(sazonal_por_dia > 0, sazonal_por_dia, 1.0)
    qualquer_evento = em_evento.any(axis=0)

    for e, data_comercial in enumerate(calendario):
        for _, ini, fim in data_comercial.janelas(datas_hist[0], datas_hist[-1]):
            i0 = int((ini - datas_hist[0]).days)
            i1 = int((fim - datas_hist[0]).days)
            r0 = i0 - JANELA_REFERENCIA_EVENTO_DIAS
            if r0 < 0 or i1 >= T:
                continue  # ocorrência (ou sua referência) fora do histórico
            janela = np.zeros(T, dtype=bool)
            janela[i0 : i1 + 1] = True
            referencia = np.zeros(T, dtype=bool)
            referencia[r0:i0] = True
            referencia &= ~qualquer_evento

            vj = saz.agregado_valido & janela[None, :]
            vr = saz.agregado_valido & referencia[None, :]
            nj, nr = vj.sum(axis=1), vr.sum(axis=1)
            media_j = np.divide(np.where(vj, Gd, 0).sum(1), nj, out=np.zeros(n_grupos), where=nj > 0)
            media_r = np.divide(np.where(vr, Gd, 0).sum(1), nr, out=np.zeros(n_grupos), where=nr > 0)
            mede = (nj * 2 >= janela.sum()) & (nr >= MINIMO_DIAS_REFERENCIA_EVENTO) & (media_r > 0)
            soma_fatores[:, e] += np.where(mede, np.divide(media_j, media_r, out=np.ones(n_grupos), where=mede), 0)
            ocorrencias[:, e] += mede
            unidades_ref[:, e] += np.where(mede, np.where(vr, saz.agregado_unidades, 0).sum(1), 0)

    fatores = np.divide(soma_fatores, ocorrencias, out=np.ones((n_grupos, n_eventos)), where=ocorrencias > 0)
    return np.clip(fatores, *LIMITES_FATOR_EVENTO), ocorrencias, unidades_ref


def _aplicar_eventos(
    saz: _Sazonalidade,
    calendario: list[DataComercial],
    fatores_grupo: np.ndarray,
    ocorrencias_grupo: np.ndarray,
    unidades_ref_grupo: np.ndarray,
    datas_fut: pd.DatetimeIndex,
) -> tuple[np.ndarray, list[list[dict]]]:
    """Fator de data comercial SKU × dia futuro, e a lista de datas
    aplicadas por SKU (para a justificativa). Cada SKU usa o efeito medido
    na sua categoria (se a categoria teve volume suficiente na referência),
    senão o da loja, senão o fator manual do arquivo, senão nenhum efeito.
    Em dias com mais de uma data comercial ativa, vale a de maior efeito."""
    n = len(saz.grupo_sku)
    n_grupos = len(saz.grupos)
    loja = n_grupos - 1
    H = len(datas_fut)
    log_fator_grupo = np.zeros((n_grupos, H))
    aplicados_grupo: list[list[dict]] = [[] for _ in range(n_grupos)]

    for e, data_comercial in enumerate(calendario):
        janelas = data_comercial.janelas(datas_fut[0], datas_fut[-1]) if H else []
        if not janelas:
            continue
        for g in range(n_grupos):
            categoria_ok = (
                g != loja
                and ocorrencias_grupo[g, e] > 0
                and unidades_ref_grupo[g, e] / ocorrencias_grupo[g, e] >= MINIMO_UNIDADES_EVENTO_CATEGORIA
            )
            if categoria_ok:
                fator, origem = fatores_grupo[g, e], f"medido na categoria {saz.grupos[g]}"
            elif ocorrencias_grupo[loja, e] > 0:
                fator, origem = fatores_grupo[loja, e], "medido na loja"
            elif data_comercial.fator_manual is not None:
                fator, origem = data_comercial.fator_manual, "informado pelo cliente"
            else:
                continue  # sem histórico e sem fator manual: não inventa efeito
            ocorr = int(ocorrencias_grupo[g if categoria_ok else loja, e]) if origem.startswith("medido") else 0
            for data, ini, fim in janelas:
                dias = (datas_fut >= ini) & (datas_fut <= fim)
                if not dias.any():
                    continue
                atual = log_fator_grupo[g, dias]
                novo = np.log(fator)
                log_fator_grupo[g, dias] = np.where(np.abs(novo) > np.abs(atual), novo, atual)
                aplicados_grupo[g].append(
                    {
                        "nome": data_comercial.nome,
                        "data": data.date().isoformat(),
                        "dias_no_horizonte": int(dias.sum()),
                        "fator": float(fator),
                        "origem": origem,
                        "ocorrencias_medidas": ocorr,
                    }
                )

    fator_sku = np.exp(log_fator_grupo[saz.grupo_sku]) if n else np.ones((0, H))
    return fator_sku, [aplicados_grupo[g] for g in saz.grupo_sku]


def _formatar_numero(valor: float, casas: int = 1) -> str:
    """Número no formato brasileiro (vírgula decimal), para a justificativa."""
    return f"{valor:.{casas}f}".replace(".", ",")


def prever_demanda(
    vendas: pd.DataFrame,
    hoje: pd.Timestamp,
    skus: list[str] | pd.Index | None = None,
    horizonte_dias: int = 90,
    estoque_atual: dict[str, float] | None = None,
    categorias: dict[str, str] | None = None,
    calendario: list[DataComercial] | None = None,
) -> ResultadoPrevisao:
    """Previsão diária de demanda por SKU para `horizonte_dias` dias a
    partir de `hoje`, usando SOMENTE vendas com `data < hoje`.

    `skus`: SKUs a prever (padrão: todos de `vendas`). SKU sem nenhuma venda
    sai com previsão 0 e método "sem_historico".
    `estoque_atual`: opcional, usado só pela heurística de ruptura final
    (ver `_inferir_ruptura_final`). Em backtest (origem no passado) não se
    passa: o estoque atual não é o estoque daquela data.
    `categorias`: sku -> categoria (de estoque.csv). Sem ele, usa a coluna
    `categoria` de vendas.csv quando existir (a mais frequente por SKU);
    SKU sem categoria herda sazonalidade direto do agregado da loja.
    `calendario`: datas comerciais (padrão: `carregar_calendario()`, isto é,
    config/calendario_comercial.json). Passe [] para desligar."""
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

    if calendario is None:
        calendario = carregar_calendario()
    categoria_sku = _categorias_por_sku(vendas, skus_idx, categorias)
    datas_hist = pd.date_range(inicio, periods=T, freq="D")
    datas_fut = pd.date_range(hoje, periods=horizonte_dias, freq="D")
    em_evento_hist = _mascara_janelas(datas_hist, calendario)
    dia_de_evento = em_evento_hist.any(axis=0)
    saz = _sazonalidade(
        hist.Y,
        validos,
        categoria_sku,
        datas_hist.dayofweek.to_numpy(),
        datas_hist.month.to_numpy() - 1,
        excluir_dias=dia_de_evento,
    )
    fatores_ev, ocorrencias_ev, unidades_ev = _fatores_eventos(saz, calendario, datas_hist, em_evento_hist)
    fator_evento_fut, eventos_aplicados = _aplicar_eventos(
        saz, calendario, fatores_ev, ocorrencias_ev, unidades_ev, datas_fut
    )
    # Base e tendência medem o nível "normal": dias de data comercial ficam
    # fora (o efeito delas volta pelo fator do evento, nas datas futuras).
    validos_nivel = validos & ~dia_de_evento[None, :]
    # Série dessazonalizada: base e tendência medem o NÍVEL, sem o efeito
    # do dia da semana nem do mês (que voltam na previsão, para as datas
    # futuras).
    fator_hist = saz.semanal[:, datas_hist.dayofweek] * saz.anual[:, datas_hist.month - 1]
    Z = hist.Y / np.where(fator_hist > 0, fator_hist, 1.0)

    base, janela, dias_usados, outliers = _media_robusta(Z, validos_nivel)
    sem_historico = np.isnan(base)
    nivel = np.where(sem_historico, 0.0, base)

    razao_tendencia, tendencia_aplicada = _razao_tendencia(Z, validos_nivel)
    fator_tendencia = _fator_tendencia(razao_tendencia, janela, horizonte_dias)
    fator_sazonal_fut = saz.semanal[:, datas_fut.dayofweek] * saz.anual[:, datas_fut.month - 1]

    diaria = nivel[:, None] * fator_tendencia * fator_sazonal_fut * fator_evento_fut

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
            "categoria": categoria_sku,
            "sazonal_nivel_herdado": saz.pai_semanal,
            "sazonal_semanal_peso_sku": saz.peso_sku_semanal,
            "sazonal_anual_peso_sku": saz.peso_sku_anual,
            "sazonal_anual_calculada": saz.anual_calculada,
            "datas_comerciais": eventos_aplicados,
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
        "Sazonalidade semanal (últimas 16 semanas) e anual (por mês, só com 12+ meses de "
        "histórico) calculadas do próprio histórico; SKU com pouco volume herda o fator da "
        "categoria, e a categoria o da loja, na proporção do volume vendido.",
        "Datas comerciais (config/calendario_comercial.json): efeito medido nas ocorrências "
        "passadas, na categoria ou na loja; sem ocorrência no histórico, só se aplica o fator "
        "informado pelo cliente no arquivo — nunca um efeito suposto. Dias dessas datas ficam "
        "fora do cálculo da demanda base, da tendência e dos fatores semanal e mensal.",
    ]
    return ResultadoPrevisao(
        skus=skus_idx,
        hoje=hoje,
        diaria=diaria,
        detalhes=detalhes,
        premissas=premissas,
        fatores_semanais=saz.semanal,
        fatores_anuais=saz.anual,
    )


def _categorias_por_sku(vendas: pd.DataFrame, skus: pd.Index, categorias: dict[str, str] | None) -> list:
    """Categoria de cada SKU: `categorias` (estoque.csv) tem prioridade; senão
    a categoria mais frequente do SKU em vendas.csv; senão None."""
    de_vendas: dict = {}
    if "categoria" in vendas.columns and not vendas.empty:
        com_categoria = vendas.dropna(subset=["categoria"])
        if not com_categoria.empty:
            de_vendas = com_categoria.groupby("sku")["categoria"].agg(lambda c: c.mode().iloc[0]).to_dict()
    resultado = []
    for sku in skus:
        valor = (categorias or {}).get(sku)
        if valor is None or (not isinstance(valor, str) and pd.isna(valor)):
            valor = de_vendas.get(sku)
        resultado.append(str(valor) if isinstance(valor, str) and valor.strip() else None)
    return resultado
