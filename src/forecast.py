"""
Previsão de demanda diária por SKU (Fase 2 do Alfred).

*** IMPORTANTE *** (mesmo princípio de `analysis.py`): toda conta aqui é
Python determinístico e testado — `numpy`/`pandas` apenas (nenhuma
dependência nova: `scipy`/`statsmodels` pesam ~210MB somados, o que
arriscaria o limite de tamanho da function serverless da Vercel somado ao
que já está em produção; `Prophet`/`statsforecast` são ainda mais pesados
e não resolvem nada que uma fórmula fechada não resolva aqui). A IA
(`ai_report.py`) só lê os números já prontos (`PrevisaoDemanda.fatores`) e
explica — nunca ajusta um fator, nunca decide uma previsão.

Componentes, combinados multiplicativamente sobre uma demanda base robusta:
tendência (limitada), sazonalidade semanal/anual (calculada do próprio
histórico, com herança por categoria/loja quando o SKU tem pouco dado),
calendário comercial (configurável, fator sempre calculado do histórico —
nunca hardcoded) e promoção (só quando informada explicitamente pelo
comprador). SKU com demanda intermitente usa Croston/SBA em vez da
demanda base multiplicativa.

Censura de ruptura: um dia sem venda por falta de estoque não é "demanda
zero" — é dado censurado, e por isso excluído do cálculo da demanda base e
dos fatores sazonais. Isso só pode ser detectado com uma leitura real de
estoque como âncora; quando a chamada não informa `estoque_atual` (caso do
backtest em janela deslizante da Parte 2, que não tem uma leitura de
estoque em cada checkpoint histórico), nenhum dia é tratado como censurado
— mesma limitação da média móvel atual, nunca um viés a favor do método
novo.

Desempenho: as funções internas trabalham em `numpy` puro (não
`pandas.Series`) — chamadas até 3.000 vezes por análise, o custo fixo por
chamada de uma operação de `pandas.Series` (criação de índice, alinhamento)
dominava o tempo mesmo em dados pequenos (mesmo problema já corrigido em
`analysis.py` na Fase 1). `prever_demanda_diaria` converte a série para
`numpy` uma única vez; só a camada de preparação em lote
(`construir_series_diarias_por_sku`, `calcular_contexto_previsao`) usa
`pandas` (uma vez por análise, não por SKU).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

JANELA_DIAS_FORECAST_PADRAO = 180
JANELA_DIAS_TENDENCIA = 60
LIMITE_TENDENCIA_PERCENTUAL = 0.5

LIMIAR_OCORRENCIAS_DIA_SEMANA = 8
LIMIAR_OCORRENCIAS_MES = 2

PERCENTUAL_MINIMO_DIAS_COM_VENDA = 0.30
MINIMO_VENDAS_PERIODO_INTERMITENTE = 12
ALPHA_CROSTON_PADRAO = 0.1

WAPE_LIMIAR_MEDIA = 0.20
WAPE_LIMIAR_BAIXA = 0.50
LIMIAR_DIAS_HISTORICO_CONFIANCA = 30


@dataclass
class PrevisaoDemanda:
    """Resultado da previsão para um SKU. `fatores` só contém os
    componentes de fato aplicados — é esse dict, nunca outro número, que
    `ai_report._justificativa` pode citar na explicação ao usuário."""

    previsao_central: float
    previsao_pessimista: float
    previsao_otimista: float
    confianca: str  # "alta" | "media" | "baixa"
    metodo: str  # "robusta" | "croston_sba"
    fatores: dict = field(default_factory=dict)
    avisos: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Reconstrução de estoque (numpy puro — mesma fórmula de
# analysis.reconstruir_estoque_retroativo, duplicada aqui só para evitar o
# custo de ida e volta por pandas.Series dentro do loop de milhares de
# SKUs; qualquer mudança na fórmula deve ser replicada nos dois lugares,
# e os dois têm teste cobrindo o mesmo comportamento) + série diária e
# censura de ruptura
# ---------------------------------------------------------------------------


def _reconstruir_estoque_retroativo_array(valores: np.ndarray, estoque_atual: float) -> np.ndarray:
    if len(valores) == 0:
        return valores
    soma_sufixo_inclusive = np.cumsum(valores[::-1])[::-1]
    soma_sufixo_apos = np.empty_like(soma_sufixo_inclusive)
    soma_sufixo_apos[:-1] = soma_sufixo_inclusive[1:]
    soma_sufixo_apos[-1] = 0.0
    return estoque_atual + soma_sufixo_apos


def _mascara_censurada_array(valores: np.ndarray, estoque_atual: float | None) -> np.ndarray:
    """Dias sem venda por falta de estoque (ver docstring do módulo). Sem
    `estoque_atual`, nenhum dia é censurado."""
    if estoque_atual is None:
        return np.zeros(len(valores), dtype=bool)
    estoque_reconstruido = _reconstruir_estoque_retroativo_array(valores, estoque_atual)
    return (estoque_reconstruido <= 0) & (valores == 0)


def _serie_diaria_vazia_ou_corte(vendas_sku: pd.DataFrame, hoje: pd.Timestamp, janela_dias: int) -> pd.Series:
    corte_inicio = (hoje - pd.Timedelta(days=janela_dias)).normalize()
    fim = hoje.normalize()
    indice_completo = pd.date_range(corte_inicio, fim - pd.Timedelta(days=1), freq="D")
    if len(indice_completo) == 0:
        return pd.Series(dtype="float64")

    # Um SKU com menos histórico do que `janela_dias` não tinha "demanda
    # zero" nos dias antes da sua primeira venda registrada — não existia
    # ainda (ou ainda não era vendido). Sem este corte, esses dias de
    # pré-história entrariam como zero real na demanda base, nos fatores
    # sazonais e na checagem de intermitência, subestimando a demanda de
    # um SKU com pouco histórico mas venda constante. Usa a primeira venda
    # de TODO o histórico do SKU (não só dentro da janela): um SKU antigo
    # que simplesmente parou de vender recentemente continua com os dias
    # zero da janela tratados como demanda real.
    vendas_antes_do_corte = vendas_sku[vendas_sku["data"] < fim]
    if vendas_antes_do_corte.empty:
        return pd.Series(0.0, index=indice_completo, dtype="float64")

    primeira_data = vendas_antes_do_corte["data"].min().normalize()
    inicio_efetivo = max(corte_inicio, primeira_data)
    indice_efetivo = pd.date_range(inicio_efetivo, fim - pd.Timedelta(days=1), freq="D")
    if len(indice_efetivo) == 0:
        return pd.Series(dtype="float64")

    sub = vendas_sku[(vendas_sku["data"] >= inicio_efetivo) & (vendas_sku["data"] < fim)]
    if sub.empty:
        return pd.Series(0.0, index=indice_efetivo, dtype="float64")
    return (
        sub.groupby(sub["data"].dt.normalize())["quantidade"]
        .sum()
        .reindex(indice_efetivo, fill_value=0.0)
        .astype("float64")
    )


def construir_series_diarias_por_sku(
    vendas: pd.DataFrame, hoje: pd.Timestamp, janela_dias: int = JANELA_DIAS_FORECAST_PADRAO
) -> dict[str, pd.Series]:
    """Série diária de vendas (zero-preenchida) de TODOS os SKUs de uma vez
    (um único groupby + pivot sobre `vendas` inteiro) em vez de um groupby
    por SKU dentro de um loop de milhares de iterações — mesmo motivo de
    desempenho do resto deste módulo (sem isso, previsão para 3.000 SKUs
    levava ~23s). Quem chama em lote (ver `analysis.py`) passa o resultado
    para `prever_demanda_diaria` via `serie_diaria_precalculada`."""
    corte_inicio = (hoje - pd.Timedelta(days=janela_dias)).normalize()
    fim = hoje.normalize()
    indice_completo = pd.date_range(corte_inicio, fim - pd.Timedelta(days=1), freq="D")
    if len(indice_completo) == 0 or vendas.empty:
        return {}

    sub = vendas[(vendas["data"] >= corte_inicio) & (vendas["data"] < fim)]
    if sub.empty:
        return {}

    tabela = (
        sub.groupby([sub["sku"], sub["data"].dt.normalize()])["quantidade"]
        .sum()
        .astype("float64")
        .unstack(fill_value=0.0)
        .reindex(columns=indice_completo, fill_value=0.0)
    )

    # Mesmo corte de pré-história de `_serie_diaria_vazia_ou_corte` (ver o
    # comentário lá) — aqui calculado uma vez para todo o lote, com a
    # primeira venda de cada SKU em TODO o histórico (não só na janela).
    primeira_data_por_sku = vendas.groupby("sku")["data"].min()

    # Linhas tiradas da matriz numpy (`tabela.loc[sku]` por SKU custava ~1 s
    # em 3.000 SKUs); o corte vira uma fatia por posição no índice diário.
    matriz = tabela.to_numpy(dtype="float64")
    resultado: dict[str, pd.Series] = {}
    for i, sku in enumerate(tabela.index):
        primeira_data = primeira_data_por_sku.get(sku)
        inicio = 0
        if primeira_data is not None:
            inicio = max(0, (max(corte_inicio, primeira_data.normalize()) - corte_inicio).days)
        resultado[sku] = pd.Series(matriz[i, inicio:], index=indice_completo[inicio:], name=sku)
    return resultado


# ---------------------------------------------------------------------------
# Demanda base e tendência (numpy)
# ---------------------------------------------------------------------------


def calcular_demanda_base(valores: np.ndarray, censurado: np.ndarray) -> float:
    """Demanda diária "típica" nos dias NÃO censurados: média aparada (corta
    os 5% mais extremos de cada lado) — resiste a pico isolado como a
    mediana, mas sem o defeito dela em séries com muitos dias zerados (vendas
    alternadas de 10 e 0 davam mediana 10, o dobro da média — auditoria
    independente de 10/11/2026)."""
    nao_censurados = np.sort(valores[~censurado])
    if nao_censurados.size == 0:
        return 0.0
    corte = int(nao_censurados.size * 0.05)
    miolo = nao_censurados[corte : nao_censurados.size - corte] if corte else nao_censurados
    return float(miolo.mean())


def calcular_fator_tendencia(
    valores: np.ndarray,
    censurado: np.ndarray,
    demanda_base: float,
    janela_dias: int = JANELA_DIAS_TENDENCIA,
) -> float:
    """Fator multiplicativo de tendência sobre a demanda base, por
    regressão linear simples (grau 1, `numpy.polyfit`) sobre os últimos
    `janela_dias` de demanda não censurada. A posição de cada dia na série
    completa (não na subsérie filtrada) já é o seu deslocamento em dias —
    a série é sempre um intervalo diário sem buracos. A variação total
    projetada é limitada a +-`LIMITE_TENDENCIA_PERCENTUAL` da demanda base
    — um SKU com pouco ou ruidoso histórico recente nunca extrapola para
    um número absurdo."""
    if demanda_base <= 0:
        return 1.0

    valores_recentes = valores[-janela_dias:]
    censurado_recente = censurado[-janela_dias:]
    posicoes = np.arange(len(valores_recentes), dtype="float64")
    x = posicoes[~censurado_recente]
    y = valores_recentes[~censurado_recente]
    if len(x) < 5 or x.max() == x.min():
        return 1.0

    inclinacao, _ = np.polyfit(x, y, 1)
    variacao_total = inclinacao * (x.max() - x.min())
    variacao_percentual = variacao_total / demanda_base

    variacao_limitada = max(min(variacao_percentual, LIMITE_TENDENCIA_PERCENTUAL), -LIMITE_TENDENCIA_PERCENTUAL)
    return 1.0 + variacao_limitada


# ---------------------------------------------------------------------------
# Sazonalidade (semanal + anual), com herança por categoria/loja (numpy)
# ---------------------------------------------------------------------------


def calcular_fatores_sazonais(
    valores: np.ndarray, censurado: np.ndarray, dias_semana: np.ndarray, meses: np.ndarray
) -> tuple[dict[int, float], dict[int, float], dict[int, int], dict[int, int]]:
    """Fator sazonal semanal (por dia da semana, 0=segunda) e anual (por
    mês, 1-12): média da demanda naquele dia/mês dividida pela média geral,
    só sobre dias não censurados. Devolve também a contagem de ocorrências
    de cada dia/mês (decide se há histórico suficiente no próprio SKU —
    ver `escolher_fator_sazonal`). `dias_semana`/`meses` são arrays
    paralelos a `valores` (um valor por dia da série)."""
    mascara_valida = ~censurado
    validos = valores[mascara_valida]
    if validos.size == 0 or validos.mean() <= 0:
        return {}, {}, {}, {}

    media_geral = validos.mean()
    dias_semana_validos = dias_semana[mascara_valida]
    meses_validos = meses[mascara_valida]

    fator_semanal: dict[int, float] = {}
    contagem_semanal: dict[int, int] = {}
    for chave in np.unique(dias_semana_validos):
        subconjunto = validos[dias_semana_validos == chave]
        fator_semanal[int(chave)] = float(subconjunto.mean() / media_geral)
        contagem_semanal[int(chave)] = int(subconjunto.size)

    fator_mensal: dict[int, float] = {}
    contagem_mensal: dict[int, int] = {}
    for chave in np.unique(meses_validos):
        subconjunto = validos[meses_validos == chave]
        fator_mensal[int(chave)] = float(subconjunto.mean() / media_geral)
        contagem_mensal[int(chave)] = int(subconjunto.size)

    return fator_semanal, fator_mensal, contagem_semanal, contagem_mensal


def escolher_fator_sazonal(
    chave: int,
    fator_sku: dict,
    contagem_sku: dict,
    limiar_ocorrencias: int,
    fator_categoria: dict | None,
    fator_loja: dict | None,
) -> tuple[float, str]:
    """Usa o fator do próprio SKU quando há ocorrências suficientes;
    senão herda da categoria; senão do agregado da loja; sem nenhum dos
    três, fator neutro (1.0) — nunca inventa um número."""
    if chave in fator_sku and contagem_sku.get(chave, 0) >= limiar_ocorrencias:
        return fator_sku[chave], "sku"
    if fator_categoria and chave in fator_categoria:
        return fator_categoria[chave], "categoria"
    if fator_loja and chave in fator_loja:
        return fator_loja[chave], "loja"
    return 1.0, "neutro"


# ---------------------------------------------------------------------------
# Calendário comercial (configurável — ver data/calendario_comercial.json)
# ---------------------------------------------------------------------------


@dataclass
class EventoComercial:
    nome: str
    regra: str  # "data_fixa:MM-DD" ou o nome de uma regra calculável (ver REGRAS_DATA_CALCULAVEL)
    janela_dias_antes: int = 3
    janela_dias_depois: int = 1


def _ultima_sexta_de_novembro(ano: int) -> pd.Timestamp:
    ultimo_dia = pd.Timestamp(year=ano, month=11, day=30)
    deslocamento = (ultimo_dia.dayofweek - 4) % 7  # 4 = sexta-feira
    return ultimo_dia - pd.Timedelta(days=deslocamento)


def _segundo_domingo_de_maio(ano: int) -> pd.Timestamp:
    primeiro_dia = pd.Timestamp(year=ano, month=5, day=1)
    deslocamento = (6 - primeiro_dia.dayofweek) % 7  # 6 = domingo
    primeiro_domingo = primeiro_dia + pd.Timedelta(days=deslocamento)
    return primeiro_domingo + pd.Timedelta(days=7)


# Regras calculáveis conhecidas (datas comerciais brasileiras que mudam de
# dia a cada ano, ou que são fixas mas vale nomear em vez de obrigar o
# cliente a saber o mês/dia de cabeça). Qualquer outra data (11.11, 12.12,
# aniversário da loja etc.) usa "data_fixa:MM-DD" no arquivo de
# configuração — não precisa estar nesta lista.
REGRAS_DATA_CALCULAVEL = {
    "black_friday": _ultima_sexta_de_novembro,
    "dia_das_maes": _segundo_domingo_de_maio,
    "dia_dos_namorados": lambda ano: pd.Timestamp(year=ano, month=6, day=12),
    "dia_do_consumidor": lambda ano: pd.Timestamp(year=ano, month=3, day=15),
    "natal": lambda ano: pd.Timestamp(year=ano, month=12, day=25),
}


def data_do_evento(evento: EventoComercial, ano: int) -> pd.Timestamp | None:
    if evento.regra.startswith("data_fixa:"):
        mes_str, dia_str = evento.regra.split(":", 1)[1].split("-")
        return pd.Timestamp(year=ano, month=int(mes_str), day=int(dia_str))
    funcao = REGRAS_DATA_CALCULAVEL.get(evento.regra)
    return funcao(ano) if funcao else None


def carregar_calendario_comercial(caminho: str | Path) -> list[EventoComercial]:
    """Lê o calendário comercial configurável (JSON editável pelo
    cliente). Arquivo ausente ou ilegível devolve lista vazia (nenhum
    evento aplicado) — nunca quebra a análise por causa de uma
    configuração opcional."""
    try:
        conteudo = json.loads(Path(caminho).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []

    eventos = []
    for item in conteudo.get("eventos", []):
        try:
            eventos.append(
                EventoComercial(
                    nome=item["nome"],
                    regra=item["regra"],
                    janela_dias_antes=int(item.get("janela_dias_antes", 3)),
                    janela_dias_depois=int(item.get("janela_dias_depois", 1)),
                )
            )
        except (KeyError, TypeError, ValueError):
            continue
    return eventos


def evento_esta_ativo(evento: EventoComercial, hoje: pd.Timestamp) -> bool:
    """Se `hoje` cai dentro da janela do evento (checa o ano de `hoje` e o
    seguinte/anterior, para cobrir evento no início de janeiro cuja janela
    comece em dezembro do ano anterior)."""
    for ano in (hoje.year - 1, hoje.year, hoje.year + 1):
        data_evento = data_do_evento(evento, ano)
        if data_evento is None:
            continue
        inicio = data_evento - pd.Timedelta(days=evento.janela_dias_antes)
        fim = data_evento + pd.Timedelta(days=evento.janela_dias_depois)
        if inicio <= hoje.normalize() <= fim:
            return True
    return False


def _janelas_do_evento(evento: EventoComercial, anos) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """(início, fim) inclusivos da janela do evento em cada ano pedido."""
    janelas = []
    for ano in anos:
        data_evento = data_do_evento(evento, ano)
        if data_evento is not None:
            janelas.append(
                (
                    data_evento - pd.Timedelta(days=evento.janela_dias_antes),
                    data_evento + pd.Timedelta(days=evento.janela_dias_depois),
                )
            )
    return janelas


def mascara_dias_de_evento(indice: pd.DatetimeIndex, eventos: list[EventoComercial]) -> np.ndarray:
    """True nos dias de `indice` que caem na janela de algum evento do calendário.
    Usada para tirar a Black Friday (e afins) das médias recentes: um pico de
    evento não é "alta sustentada" de demanda."""
    mascara = np.zeros(len(indice), dtype=bool)
    if len(indice) == 0:
        return mascara
    anos = range(indice.min().year - 1, indice.max().year + 2)
    for evento in eventos:
        for inicio, fim in _janelas_do_evento(evento, anos):
            mascara |= np.asarray((indice >= inicio) & (indice <= fim))
    return mascara


def fator_eventos_no_horizonte(
    hoje: pd.Timestamp, horizonte_dias: int, categoria: str | None, contexto: ContextoPrevisao
) -> tuple[float, list[str]]:
    """Fator médio dos eventos que caem DENTRO do horizonte da compra
    [hoje, hoje + horizonte): cada evento pesa pela fração de dias do horizonte
    que ele ocupa. Antes o evento só entrava se `hoje` já estivesse na janela
    — quem comprava em 01/12 comprava sem o Natal."""
    if not categoria or horizonte_dias <= 0:
        return 1.0, []
    inicio_h = hoje.normalize()
    fim_h = inicio_h + pd.Timedelta(days=horizonte_dias - 1)
    fator, nomes = 1.0, []
    for evento in contexto.eventos:
        fator_evento = contexto.fator_evento_por_categoria.get((categoria, evento.nome))
        for inicio, fim in _janelas_do_evento(evento, (hoje.year - 1, hoje.year, hoje.year + 1)):
            dias = (min(fim, fim_h) - max(inicio, inicio_h)).days + 1
            if dias <= 0:
                continue
            if fator_evento is None:
                nomes.append(f"{evento.nome} (sem histórico)")
                continue
            fator += dias / horizonte_dias * (fator_evento - 1.0)
            nomes.append(evento.nome)
    return max(fator, 0.0), nomes


def calcular_fator_evento(serie_completa: pd.Series, evento: EventoComercial) -> float | None:
    """Compara a demanda dentro da janela do evento (nos anos cobertos
    pelo histórico) com a demanda normal — mesmo princípio dos fatores
    sazonais. Evento sem nenhuma ocorrência no histórico devolve None
    (nenhum fator aplicado), nunca um número inventado. Usada só na
    preparação em lote (`calcular_contexto_previsao`, uma vez por
    categoria) — não precisa ser rápida por SKU."""
    if serie_completa.empty:
        return None
    anos = range(serie_completa.index.min().year, serie_completa.index.max().year + 2)
    trechos = []
    for ano in anos:
        data_evento = data_do_evento(evento, ano)
        if data_evento is None:
            continue
        inicio = data_evento - pd.Timedelta(days=evento.janela_dias_antes)
        fim = data_evento + pd.Timedelta(days=evento.janela_dias_depois + 1)
        trecho = serie_completa[(serie_completa.index >= inicio) & (serie_completa.index < fim)]
        if not trecho.empty:
            trechos.append(trecho)

    if not trechos:
        return None
    media_geral = serie_completa.mean()
    if media_geral <= 0:
        return None
    return float(pd.concat(trechos).mean() / media_geral)


# ---------------------------------------------------------------------------
# Promoção (opcional — só aplicada quando informada pelo comprador)
# ---------------------------------------------------------------------------


def estimar_lift_promocao(vendas_sku: pd.DataFrame) -> float | None:
    """Lift médio de demanda em dias com promoção vs. sem (coluna opcional
    `em_promocao`), controlando por dia da semana. None quando a coluna
    não existe ou não há dias suficientes dos dois tipos para comparar —
    nunca inventa um efeito. Só chamada quando o comprador informa
    promoção planejada (não está no caminho rápido de milhares de SKUs por
    análise)."""
    if "em_promocao" not in vendas_sku.columns or vendas_sku.empty:
        return None

    diario = vendas_sku.groupby(vendas_sku["data"].dt.normalize()).agg(
        quantidade=("quantidade", "sum"), em_promocao=("em_promocao", "max")
    )
    diario["dia_semana"] = diario.index.dayofweek

    lifts = []
    for _, grupo in diario.groupby("dia_semana"):
        com_promocao = grupo.loc[grupo["em_promocao"] == True, "quantidade"]  # noqa: E712
        sem_promocao = grupo.loc[grupo["em_promocao"] == False, "quantidade"]  # noqa: E712
        if len(com_promocao) >= 2 and len(sem_promocao) >= 2 and sem_promocao.mean() > 0:
            lifts.append(com_promocao.mean() / sem_promocao.mean() - 1.0)

    if not lifts:
        return None
    return float(np.median(lifts))


# ---------------------------------------------------------------------------
# Demanda intermitente (Croston/SBA) — numpy
# ---------------------------------------------------------------------------


def eh_demanda_intermitente(valores: np.ndarray, censurado: np.ndarray) -> bool:
    nao_censurados = valores[~censurado]
    if nao_censurados.size == 0:
        return True
    dias_com_venda = int((nao_censurados > 0).sum())
    percentual_com_venda = dias_com_venda / nao_censurados.size
    return (
        percentual_com_venda < PERCENTUAL_MINIMO_DIAS_COM_VENDA
        or float(nao_censurados.sum()) < MINIMO_VENDAS_PERIODO_INTERMITENTE
    )


def prever_croston_sba(valores: np.ndarray, censurado: np.ndarray, alpha: float = ALPHA_CROSTON_PADRAO) -> float:
    """Croston com correção SBA (Syntetos-Boylan Approximation): suaviza
    exponencialmente o tamanho da demanda quando ela ocorre e o intervalo
    entre ocorrências; previsão = tamanho suavizado / intervalo suavizado
    x (1 − alpha/2) — a correção SBA remove o viés positivo conhecido do
    Croston puro."""
    validos = valores[~censurado]
    posicoes_com_venda = np.flatnonzero(validos > 0)

    if len(posicoes_com_venda) == 0:
        return 0.0

    tamanhos = validos[posicoes_com_venda]
    tamanho_suavizado = float(tamanhos[0])
    for valor in tamanhos[1:]:
        tamanho_suavizado = alpha * float(valor) + (1 - alpha) * tamanho_suavizado

    if len(posicoes_com_venda) == 1:
        intervalo_suavizado = float(validos.size) / len(posicoes_com_venda)
    else:
        intervalos = np.diff(posicoes_com_venda).astype("float64")
        intervalo_suavizado = intervalos[0]
        for valor in intervalos[1:]:
            intervalo_suavizado = alpha * float(valor) + (1 - alpha) * intervalo_suavizado

    if intervalo_suavizado <= 0:
        intervalo_suavizado = 1.0

    return (tamanho_suavizado / intervalo_suavizado) * (1 - alpha / 2)


# ---------------------------------------------------------------------------
# Erro histórico (proxy rápida), intervalo de previsão e confiança (numpy)
# ---------------------------------------------------------------------------


def calcular_erro_historico(
    valores: np.ndarray, censurado: np.ndarray, previsao_central: float
) -> tuple[float, float, float]:
    """WAPE e os percentis empíricos (10º/90º) do resíduo (dia real menos
    previsão central), sobre os dias não censurados. É uma proxy rápida —
    compara contra a própria previsão central, não um walk-forward dia a
    dia completo (esse walk-forward é o que a Parte 2/backtest comparativo
    mede de verdade, agregado); ainda assim mede bem se a demanda do SKU é
    estável ou ruidosa ao redor do nível previsto, a custo baixo o
    suficiente para rodar em lote com milhares de SKUs."""
    validos = valores[~censurado]
    if validos.size == 0 or previsao_central <= 0:
        return 1.0, 0.0, 0.0

    soma_vendida = float(validos.sum())
    if soma_vendida <= 0:
        return 1.0, 0.0, 0.0

    residuos = validos - previsao_central
    wape = float(np.abs(residuos).sum() / soma_vendida)
    delta_pessimista = float(np.percentile(residuos, 10))
    delta_otimista = float(np.percentile(residuos, 90))
    return wape, delta_pessimista, delta_otimista


def determinar_confianca(metodo: str, dias_historico: int, wape: float, origem_sazonalidade: str) -> str:
    """Regra explícita (nunca uma "sensação" da IA): baixa quando o
    método é Croston/SBA, o histórico é curto, ou o erro histórico (WAPE)
    é alto; média quando o erro é moderado ou a sazonalidade foi herdada
    da categoria/loja; alta no resto."""
    if metodo == "croston_sba" or dias_historico < LIMIAR_DIAS_HISTORICO_CONFIANCA or wape > WAPE_LIMIAR_BAIXA:
        return "baixa"
    if wape > WAPE_LIMIAR_MEDIA or origem_sazonalidade != "sku":
        return "media"
    return "alta"


# ---------------------------------------------------------------------------
# Contexto pré-calculado em lote (nunca recalculado por SKU — mesmo motivo
# de desempenho do resto do projeto) + orquestrador principal
# ---------------------------------------------------------------------------


@dataclass
class ContextoPrevisao:
    """Agregados calculados uma vez por análise (nunca por SKU) —
    ver `calcular_contexto_previsao`."""

    fatores_sazonais_semanais_loja: dict[int, float] = field(default_factory=dict)
    fatores_sazonais_mensais_loja: dict[int, float] = field(default_factory=dict)
    fatores_sazonais_semanais_categoria: dict[str, dict[int, float]] = field(default_factory=dict)
    fatores_sazonais_mensais_categoria: dict[str, dict[int, float]] = field(default_factory=dict)
    eventos: list[EventoComercial] = field(default_factory=list)
    fator_evento_por_categoria: dict[tuple[str, str], float] = field(default_factory=dict)


def calcular_contexto_previsao(
    vendas: pd.DataFrame,
    categoria_por_sku: dict[str, str],
    hoje: pd.Timestamp,
    eventos: list[EventoComercial],
    janela_dias: int = JANELA_DIAS_FORECAST_PADRAO,
) -> ContextoPrevisao:
    """Calcula, uma única vez para todo o lote, os fatores sazonais da loja
    inteira e de cada categoria, e o fator de cada evento do calendário por
    categoria — usados como fallback quando um SKU não tem histórico
    suficiente (ver `escolher_fator_sazonal`/`calcular_fator_evento`)."""
    if vendas.empty:
        return ContextoPrevisao(eventos=eventos)

    corte_inicio = (hoje - pd.Timedelta(days=janela_dias)).normalize()
    fim = hoje.normalize()

    def _fatores_sazonais_de(serie: pd.Series) -> tuple[dict, dict]:
        if serie.empty:
            return {}, {}
        valores = serie.to_numpy(dtype="float64")
        sem_censura = np.zeros(len(valores), dtype=bool)
        dias_semana = serie.index.dayofweek.to_numpy()
        meses = serie.index.month.to_numpy()
        fator_semanal, fator_mensal, _, _ = calcular_fatores_sazonais(valores, sem_censura, dias_semana, meses)
        return fator_semanal, fator_mensal

    serie_loja = (
        vendas[(vendas["data"] >= corte_inicio) & (vendas["data"] < fim)]
        .groupby(vendas["data"].dt.normalize())["quantidade"]
        .sum()
    )
    fator_semanal_loja, fator_mensal_loja = _fatores_sazonais_de(serie_loja)

    categoria_por_sku_serie = vendas["sku"].map(categoria_por_sku)
    fatores_semanais_categoria: dict[str, dict[int, float]] = {}
    fatores_mensais_categoria: dict[str, dict[int, float]] = {}
    fator_evento_por_categoria: dict[tuple[str, str], float] = {}

    for categoria in sorted(set(categoria_por_sku.values())):
        vendas_categoria = vendas[categoria_por_sku_serie == categoria]
        serie_categoria_completa = vendas_categoria.groupby(vendas_categoria["data"].dt.normalize())["quantidade"].sum()
        serie_categoria_janela = serie_categoria_completa[
            (serie_categoria_completa.index >= corte_inicio) & (serie_categoria_completa.index < fim)
        ]
        fator_semanal_cat, fator_mensal_cat = _fatores_sazonais_de(serie_categoria_janela)
        if fator_semanal_cat:
            fatores_semanais_categoria[categoria] = fator_semanal_cat
        if fator_mensal_cat:
            fatores_mensais_categoria[categoria] = fator_mensal_cat

        for evento in eventos:
            fator = calcular_fator_evento(serie_categoria_completa, evento)
            if fator is not None:
                fator_evento_por_categoria[(categoria, evento.nome)] = fator

    return ContextoPrevisao(
        fatores_sazonais_semanais_loja=fator_semanal_loja,
        fatores_sazonais_mensais_loja=fator_mensal_loja,
        fatores_sazonais_semanais_categoria=fatores_semanais_categoria,
        fatores_sazonais_mensais_categoria=fatores_mensais_categoria,
        eventos=eventos,
        fator_evento_por_categoria=fator_evento_por_categoria,
    )


def prever_demanda_diaria(
    vendas_sku: pd.DataFrame,
    hoje: pd.Timestamp,
    categoria: str | None = None,
    contexto: ContextoPrevisao | None = None,
    estoque_atual: float | None = None,
    promocao_planejada: bool = False,
    janela_dias: int = JANELA_DIAS_FORECAST_PADRAO,
    serie_diaria_precalculada: pd.Series | None = None,
    para_compra: bool = False,
) -> PrevisaoDemanda:
    """Previsão de demanda diária para um único SKU. Chamável com qualquer
    `hoje` (inclusive um checkpoint no passado, para o backtest em janela
    deslizante da Parte 2) — só olha `vendas_sku` com `data < hoje`, nunca
    dado futuro em relação a esse corte.

    `serie_diaria_precalculada` (opcional): a série diária já calculada em
    lote para TODOS os SKUs (ver `construir_series_diarias_por_sku`) —
    quem chama em lote (milhares de SKUs) deve sempre passar isso, para
    não pagar o custo de um `groupby` novo por SKU. `vendas_sku` ainda é
    usado para estimar o lift de promoção (1.6), que depende de uma coluna
    que não faz parte da série diária."""
    avisos: list[str] = []
    contexto = contexto or ContextoPrevisao()

    serie = (
        serie_diaria_precalculada
        if serie_diaria_precalculada is not None
        else _serie_diaria_vazia_ou_corte(vendas_sku, hoje, janela_dias)
    )
    valores = serie.to_numpy(dtype="float64")
    censurado = _mascara_censurada_array(valores, estoque_atual)

    if estoque_atual is None:
        avisos.append(
            "sem leitura de estoque nesta chamada — censura de ruptura não aplicada "
            "(mesma limitação da média móvel atual)"
        )

    dias_historico = int((~censurado).sum())

    if valores.size == 0 or eh_demanda_intermitente(valores, censurado):
        previsao_central = prever_croston_sba(valores, censurado) if valores.size else 0.0
        metodo = "croston_sba"
        fatores: dict = {"demanda_base": previsao_central}
        origem_sazonalidade = "neutro"
    else:
        dias_semana = serie.index.dayofweek.to_numpy()
        meses = serie.index.month.to_numpy()

        demanda_base = calcular_demanda_base(valores, censurado)
        fator_tendencia = calcular_fator_tendencia(valores, censurado, demanda_base)

        fator_semanal_sku, fator_mensal_sku, contagem_semanal_sku, contagem_mensal_sku = calcular_fatores_sazonais(
            valores, censurado, dias_semana, meses
        )

        fator_cat_semanal = contexto.fatores_sazonais_semanais_categoria.get(categoria) if categoria else None
        fator_cat_mensal = contexto.fatores_sazonais_mensais_categoria.get(categoria) if categoria else None

        fator_semanal, origem_semanal = escolher_fator_sazonal(
            hoje.dayofweek,
            fator_semanal_sku,
            contagem_semanal_sku,
            LIMIAR_OCORRENCIAS_DIA_SEMANA,
            fator_cat_semanal,
            contexto.fatores_sazonais_semanais_loja,
        )
        fator_mensal, origem_mensal = escolher_fator_sazonal(
            hoje.month,
            fator_mensal_sku,
            contagem_mensal_sku,
            LIMIAR_OCORRENCIAS_MES,
            fator_cat_mensal,
            contexto.fatores_sazonais_mensais_loja,
        )
        # Auditoria independente de 10/11/2026 (viés para cima):
        # - o fator do dia da semana é o de HOJE; a taxa alimenta uma compra
        #   que cobre semanas inteiras, onde os dias se compensam -> neutro;
        # - "sazonalidade do mês" com menos de 1 ano de histórico só repete a
        #   tendência recente (conta o mesmo efeito duas vezes) -> neutro.
        if para_compra and fator_semanal != 1.0:
            avisos.append(
                f"efeito do dia da semana ({fator_semanal:.2f}) não aplicado: a compra cobre semanas inteiras"
            )
        if para_compra:
            fator_semanal, origem_semanal = 1.0, "neutro"
        dias_de_historico = (hoje - serie.index.min()).days if len(serie.index) else 0
        primeira_venda = serie.index[valores > 0].min() if (valores > 0).any() else None
        if para_compra and (primeira_venda is None or (hoje - primeira_venda).days < 365 or dias_de_historico < 365):
            fator_mensal, origem_mensal = 1.0, "neutro"
        origem_sazonalidade = "sku" if origem_semanal == "sku" and origem_mensal == "sku" else "categoria_ou_loja"

        previsao_central = demanda_base * fator_tendencia * fator_semanal * fator_mensal

        fatores = {
            "demanda_base": demanda_base,
            "tendencia": fator_tendencia,
            "sazonal_semanal": fator_semanal,
            "sazonal_semanal_origem": origem_semanal,
            "sazonal_anual": fator_mensal,
            "sazonal_anual_origem": origem_mensal,
        }

        # Na compra, o evento entra pelo horizonte (ver `fator_eventos_no_horizonte`,
        # aplicado em analysis.py depois do piso/teto); aqui só fora da compra.
        for evento in [] if para_compra else contexto.eventos:
            if categoria and evento_esta_ativo(evento, hoje):
                fator_evento = contexto.fator_evento_por_categoria.get((categoria, evento.nome))
                if fator_evento is not None:
                    previsao_central *= fator_evento
                    fatores["evento"] = evento.nome
                    fatores["fator_evento"] = fator_evento
                else:
                    avisos.append(
                        f"'{evento.nome}' está na janela, mas sem histórico suficiente nesta categoria "
                        "para estimar o efeito — previsão não ajustada para o evento"
                    )

        if promocao_planejada:
            fator_promocao = estimar_lift_promocao(vendas_sku)
            if fator_promocao is not None:
                previsao_central *= 1 + fator_promocao
                fatores["promocao_lift"] = fator_promocao
            else:
                avisos.append(
                    "promoção informada, mas sem dado histórico suficiente (coluna 'em_promocao') "
                    "para estimar o efeito — previsão não ajustada"
                )

        metodo = "robusta"

    previsao_central = max(previsao_central, 0.0)
    wape, delta_pessimista, delta_otimista = calcular_erro_historico(valores, censurado, previsao_central)
    confianca = determinar_confianca(metodo, dias_historico, wape, origem_sazonalidade)

    return PrevisaoDemanda(
        previsao_central=previsao_central,
        previsao_pessimista=max(previsao_central + delta_pessimista, 0.0),
        previsao_otimista=max(previsao_central + delta_otimista, previsao_central),
        confianca=confianca,
        metodo=metodo,
        fatores=fatores,
        avisos=avisos,
    )
