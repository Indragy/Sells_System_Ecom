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
import os
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

import forecast
import selecao_metodo

JANELAS_DIAS = (7, 14, 30)
CANAIS = {"Mercado Livre": "ml", "Shopee": "shopee"}

# Peso dado a cada janela ao compor a "velocidade de referência" usada nas
# demais contas (ponto de pedido, quantidade sugerida etc.). Dá mais peso ao
# curto prazo, mas sem ignorar a tendência de 30 dias.
PESOS_VELOCIDADE_REFERENCIA = {7: 0.5, 14: 0.3, 30: 0.2}

_TOLERANCIA_CONTA = 1e-6
FOLGA_TETO_PREVISAO = 1.25
Z_TETO_SEGURANCA_SKU_NOVO = 1.65
# Compra que, por causa do pedido mínimo ou da caixa, cobre mais dias que isto
# ganha alerta de capital parado (auditoria 05/11/2026, falha 7).
DIAS_ALERTA_EXCESSO_POR_MINIMO = 90
SELECAO_METODO_LIGADA = os.environ.get("ALFRED_SELECAO_METODO", "1") != "0"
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
    # Simulação de 09/12/2026: com prazo longo, o pico de lançamento virava
    # 130 dias de venda de segurança. Teto = z(95%) × σ × √prazo, supondo
    # σ = demanda (coeficiente de variação 1, conservador para SKU novo).
    teto = Z_TETO_SEGURANCA_SKU_NOVO * demanda_diaria_planejada * math.sqrt(max(lead_time_maximo_dias, 0.0))
    return max(min(bruto, teto), 0.0)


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
    """Curva ABC pela participação ACUMULADA no faturamento do período
    (auditoria 05/11/2026; a regra antiga cortava por contagem de SKU,
    20%/30%/50%, o que não é curva ABC):

    - SKUs em ordem decrescente de faturamento;
    - A: os que formam os primeiros 80% (inclui o que cruza os 80%);
    - B: os que formam os 15% seguintes (até 95%, inclui o que cruza);
    - C: o restante (os últimos 5%).

    Usada para o nível de serviço do estoque de segurança (z por classe) e
    para a ordem da lista de compras (A primeiro dentro da mesma urgência).
    SKU sem faturamento positivo não aparece; quem chama usa "C".
    """
    if vendas.empty:
        return pd.Series(dtype="string")

    faturamento_por_sku = (vendas["quantidade"] * vendas["preco_unitario"]).groupby(vendas["sku"]).sum()
    faturamento_por_sku = faturamento_por_sku[faturamento_por_sku > 0].sort_values(ascending=False, kind="stable")
    total = float(faturamento_por_sku.sum())
    if total <= 0:
        return pd.Series(dtype="string")

    participacao = faturamento_por_sku / total
    acumulado_antes = participacao.cumsum() - participacao
    classes = pd.Series("C", index=faturamento_por_sku.index, dtype="string")
    classes[acumulado_antes < 0.95 - 1e-9] = "B"
    classes[acumulado_antes < 0.80 - 1e-9] = "A"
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
    df["velocidade_referencia"] = (
        sum(df[f"velocidade_{janela}d_total"] * peso for janela, peso in PESOS_VELOCIDADE_REFERENCIA.items())
        / pesos_soma
    )

    return df


def _medias_sem_evento(
    serie: pd.Series | None, dias_recentes: pd.DatetimeIndex, eh_evento: np.ndarray
) -> tuple[float, float, float]:
    """Médias de 7/14/30 dias (mesma regra de `calcular_velocidade_vendas`:
    dia sem venda conta como 0) sem os dias de evento do calendário."""
    valores = (
        serie.reindex(dias_recentes, fill_value=0.0).to_numpy(dtype="float64")
        if serie is not None
        else np.zeros(len(dias_recentes))
    )
    return _medias_numpy(valores, eh_evento)


def _medias_numpy(valores: np.ndarray, eh_evento: np.ndarray) -> tuple[float, float, float]:
    """Núcleo de `_medias_sem_evento`: `valores` termina ontem e tem pelo
    menos 30 dias (zeros antes da primeira venda)."""
    medias = []
    for janela in JANELAS_DIAS:
        v, e = valores[-janela:], eh_evento[-janela:]
        dias_validos = int((~e).sum())
        medias.append(float(v[~e].sum() / dias_validos) if dias_validos else float(v.mean()))
    return medias[0], medias[1], medias[2]


def calcular_cobertura(estoque_atual: int, velocidade_referencia: float) -> float | None:
    """Cobertura de estoque em dias. Retorna None quando não há velocidade de venda
    (não dá para estimar quantos dias um estoque "dura" se não há consumo)."""
    if velocidade_referencia <= 0:
        return None
    return estoque_atual / velocidade_referencia


def calcular_data_ruptura(hoje: pd.Timestamp, cobertura_dias: float | None) -> pd.Timestamp | None:
    """Data estimada em que o estoque chega a zero, assumindo velocidade constante."""
    if cobertura_dias is None:
        return None
    return hoje + pd.Timedelta(days=cobertura_dias)


def reconstruir_estoque_retroativo(vendas_diarias: pd.Series, estoque_atual: float) -> pd.Series:
    """Reconstrói retroativamente o estoque de um SKU ao longo de
    `vendas_diarias` (uma série com um valor por dia, ordenada do dia mais
    antigo para o mais recente, dias sem venda já em 0 — nunca ausentes),
    usando o estoque ATUAL como âncora no último dia da série:
    `estoque(dia) = estoque_atual + soma(vendas de "dia+1" até o fim)`.

    Única fonte real disponível neste sistema para "o que o estoque era no
    passado": não há snapshot diário de estoque nem histórico de compras já
    feitas, então esta reconstrução assume que nenhuma compra aconteceu
    dentro da janela — por isso só é confiável para detectar uma ruptura
    ainda em curso ou muito recente (estoque_atual baixo/zerado), nunca um
    episódio no meio do período já resolvido por uma reposição real não
    registrada aqui. Usada por `backtest.py` (detectar dias de ruptura) e
    por `forecast.py` (marcar dias censurados por falta de estoque, para não
    tratar "sem venda por ruptura" como "demanda zero")."""
    if vendas_diarias.empty:
        return vendas_diarias.astype("float64")
    soma_sufixo_inclusive = vendas_diarias.iloc[::-1].cumsum().iloc[::-1]
    soma_sufixo_apos = soma_sufixo_inclusive.shift(-1, fill_value=0.0)
    return estoque_atual + soma_sufixo_apos


def custo_total_unitario(linha: pd.Series) -> float:
    """Custo de colocar uma unidade no estoque: preço × (1 + impostos%) +
    frete por unidade. Colunas ausentes valem 0 (custo já "posto")."""
    custo = float(linha["custo_unitario"])
    impostos = float(linha.get("impostos_percentual", 0.0) or 0.0)
    frete = float(linha.get("frete_unitario", 0.0) or 0.0)
    return custo * (1 + impostos / 100) + frete


@dataclass
class SelecaoFornecedor:
    """Resultado da escolha de fornecedor de um SKU.

    `linha` é sempre um fornecedor de REFERÊNCIA (para lead time, MOQ e custo
    usados nas contas), mesmo quando `nome` é None (nenhum ativo: não há
    recomendação de compra). `viavel` é False quando nenhum ativo chega antes
    da ruptura prevista — aí `nome` é o mais rápido e `alerta` explica."""

    linha: pd.Series
    nome: str | None
    viavel: bool
    alerta: str | None
    descartados: list[dict]
    custo_total_unitario: float


def _formatar_dias(valor: float) -> str:
    return f"{valor:.0f}"


def taxa_prazo_pagamento_mensal() -> float:
    """Custo do dinheiro (% ao mês) para comparar fornecedor à vista com
    fornecedor a prazo (ALFRED_TAXA_PRAZO_PAGAMENTO_MENSAL). Padrão 0: o
    prazo de pagamento só desempata."""
    try:
        return max(float(os.environ.get("ALFRED_TAXA_PRAZO_PAGAMENTO_MENSAL", "0") or 0), 0.0) / 100
    except ValueError:
        return 0.0


def _motivo_preterido(r: dict, escolhido: dict, taxa_mensal: float) -> str:
    if taxa_mensal > 0 and (r["_prazo_pagamento"] or escolhido["_prazo_pagamento"]):
        return (
            f"custo a valor presente R$ {r['_custo_comparavel']:.2f}/un (R$ {r['_custo_total']:.2f} pagos em "
            f"{r['_prazo_pagamento']} dias, taxa {taxa_mensal * 100:.1f}% ao mês), maior que "
            f"R$ {escolhido['_custo_comparavel']:.2f}/un do escolhido"
        )
    if round(r["_custo_comparavel"], 6) > round(escolhido["_custo_comparavel"], 6):
        return (
            f"custo total R$ {r['_custo_total']:.2f}/un, maior que R$ {escolhido['_custo_total']:.2f}/un do escolhido"
        )
    if r["lead_time_dias"] != escolhido["lead_time_dias"]:
        return (
            f"mesmo custo, mas chega em {int(r['lead_time_dias'])} dias contra "
            f"{int(escolhido['lead_time_dias'])} do escolhido"
        )
    return (
        f"mesmo custo e prazo de entrega, mas o pagamento é em {r['_prazo_pagamento']} dias contra "
        f"{escolhido['_prazo_pagamento']} do escolhido"
    )


def selecionar_fornecedor(fornecedores_sku: pd.DataFrame, cobertura_dias: float | None) -> SelecaoFornecedor:
    """Escolhe o fornecedor de um SKU (auditoria 05/11/2026, item 3):

    1. descarta o inativo — inclusive quando é o único (o atalho antigo de
       "um fornecedor só" recomendava fornecedor desativado);
    2. descarta o que não chega antes da ruptura (lead time > cobertura);
    3. entre os que sobram, o menor CUSTO TOTAL (preço + impostos + frete),
       com o menor lead time como desempate;
    4. se nenhum ativo chega a tempo, não esconde: indica o mais rápido como
       melhor opção possível e alerta a ruptura provável;
    5. se nenhum está ativo, não recomenda ninguém e alerta.
    """
    # Caminho rápido do caso mais comum (1 fornecedor ativo que chega a
    # tempo): sem cópia nem ordenação — chamado uma vez por SKU, milhares de vezes.
    if len(fornecedores_sku) == 1:
        unico = fornecedores_sku.iloc[0]
        if bool(unico["ativo"]) and (cobertura_dias is None or unico["lead_time_dias"] <= cobertura_dias):
            return SelecaoFornecedor(
                linha=unico,
                nome=str(unico["fornecedor"]),
                viavel=True,
                alerta=None,
                descartados=[],
                custo_total_unitario=custo_total_unitario(unico),
            )

    # Contas em listas Python simples (não em DataFrame): o SKU tem poucos
    # fornecedores e esta função roda uma vez por SKU — com 5.000 SKUs, a
    # versão em pandas era metade do tempo da análise (ver tests/test_carga.py).
    colunas = list(fornecedores_sku.columns)
    registros = [
        dict(zip(colunas, valores, strict=True)) for valores in fornecedores_sku.itertuples(index=False, name=None)
    ]
    taxa_mensal = taxa_prazo_pagamento_mensal()
    for posicao, r in enumerate(registros):
        impostos = float(r.get("impostos_percentual", 0.0) or 0.0)
        frete = float(r.get("frete_unitario", 0.0) or 0.0)
        r["_custo_total"] = float(r["custo_unitario"]) * (1 + impostos / 100) + frete
        r["_prazo_pagamento"] = int(r.get("prazo_pagamento_dias", 0) or 0)
        r["_custo_comparavel"] = r["_custo_total"] / (1 + taxa_mensal) ** (r["_prazo_pagamento"] / 30)
        r["_posicao"] = posicao

    def _linha(r: dict) -> pd.Series:
        return fornecedores_sku.iloc[r["_posicao"]]

    def _mais_rapido(lista: list[dict]) -> dict:
        return sorted(lista, key=lambda r: (r["lead_time_dias"], r["_custo_total"]))[0]

    descartados: list[dict] = []
    ativos = [r for r in registros if bool(r["ativo"])]
    for r in registros:
        if not bool(r["ativo"]):
            descartados.append({"fornecedor": str(r["fornecedor"]), "motivo": "fornecedor inativo"})

    if not ativos:
        referencia = _mais_rapido(registros)
        return SelecaoFornecedor(
            linha=_linha(referencia),
            nome=None,
            viavel=False,
            alerta=(
                "Nenhum fornecedor ativo para este SKU (todos marcados como inativo) — sem recomendação "
                "de compra até cadastrar ou reativar um fornecedor."
            ),
            descartados=descartados,
            custo_total_unitario=float(referencia["_custo_total"]),
        )

    if cobertura_dias is None:
        viaveis = ativos
    else:
        viaveis = [r for r in ativos if r["lead_time_dias"] <= cobertura_dias]
        for r in ativos:
            if not r["lead_time_dias"] <= cobertura_dias:
                descartados.append(
                    {
                        "fornecedor": str(r["fornecedor"]),
                        "motivo": (
                            f"chega em {int(r['lead_time_dias'])} dias, depois da ruptura prevista "
                            f"em {_formatar_dias(cobertura_dias)} dias"
                        ),
                    }
                )

    if not viaveis:
        mais_rapido = _mais_rapido(ativos)
        descartados = [d for d in descartados if d["fornecedor"] != str(mais_rapido["fornecedor"])]
        falta = int(mais_rapido["lead_time_dias"]) - (cobertura_dias or 0)
        return SelecaoFornecedor(
            linha=_linha(mais_rapido),
            nome=str(mais_rapido["fornecedor"]),
            viavel=False,
            alerta=(
                f"Nenhum fornecedor chega antes da ruptura (estoque para {_formatar_dias(cobertura_dias or 0)} "
                f"dias). O mais rápido, {mais_rapido['fornecedor']}, leva {int(mais_rapido['lead_time_dias'])} "
                f"dias: falta de cerca de {_formatar_dias(falta)} dias é provável. Negocie prazo ou busque "
                "fornecedor alternativo."
            ),
            descartados=descartados,
            custo_total_unitario=float(mais_rapido["_custo_total"]),
        )

    # Menor custo (a valor presente, se houver taxa configurada); empate:
    # menor prazo de entrega; depois, mais dias para pagar.
    escolhido = sorted(
        viaveis, key=lambda r: (round(r["_custo_comparavel"], 6), r["lead_time_dias"], -r["_prazo_pagamento"])
    )[0]
    for r in viaveis:
        if r["fornecedor"] != escolhido["fornecedor"]:
            descartados.append(
                {"fornecedor": str(r["fornecedor"]), "motivo": _motivo_preterido(r, escolhido, taxa_mensal)}
            )
    return SelecaoFornecedor(
        linha=_linha(escolhido),
        nome=str(escolhido["fornecedor"]),
        viavel=True,
        alerta=None,
        descartados=descartados,
        custo_total_unitario=float(escolhido["_custo_total"]),
    )


def escolher_fornecedor_recomendado(fornecedores_sku: pd.DataFrame) -> pd.Series:
    """Compatibilidade: fornecedor de referência sem considerar ruptura
    (usado por backtest/relatórios antigos). Nunca devolve um inativo quando
    existe algum ativo. A decisão de compra usa `selecionar_fornecedor`."""
    return selecionar_fornecedor(fornecedores_sku, cobertura_dias=None).linha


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
    multiplo_caixa: int = 1,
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
    # Tolerância de ponto flutuante: 150 un / 30 dias vira 4,999999999999996
    # e o ponto de pedido 69,99999…; a regra é "comprar quando posição <=
    # ponto de pedido", e o limite exato não pode virar "não comprar".
    if estoque_atual > ponto_pedido + _TOLERANCIA_CONTA:
        return 0

    horizonte_efetivo = max(horizonte_cobertura_alvo_dias, lead_time_dias)
    necessidade_bruta = velocidade_referencia * horizonte_efetivo + estoque_seguranca - estoque_atual
    necessidade_bruta = max(necessidade_bruta, 0.0)

    if necessidade_bruta <= _TOLERANCIA_CONTA:
        return 0
    necessidade_bruta = round(necessidade_bruta, 6)  # 99,99999999 -> 100 (não 101 depois do teto)

    quantidade = math.ceil(max(necessidade_bruta, quantidade_minima_pedido))
    # Fornecedor só vende caixa fechada: sobe para o próximo múltiplo
    # (depois do MOQ, para nunca ficar abaixo dele).
    multiplo = max(int(multiplo_caixa or 1), 1)
    return math.ceil(quantidade / multiplo) * multiplo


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


def carregar_taxas_canais() -> dict[str, dict[str, float]]:
    """Taxas por canal configuradas pelo dono (arquivo JSON apontado por
    ALFRED_TAXAS_CANAIS), ex.: {"Mercado Livre": {"comissao_percentual": 16,
    "tarifa_fixa": 6, "frete_unitario": 0}}. Sem arquivo: {} — o Alfred não
    inventa taxa; a margem sai marcada como bruta."""
    import json
    import os

    caminho = os.environ.get("ALFRED_TAXAS_CANAIS")
    if not caminho:
        return {}
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            bruto = json.load(arquivo)
    except (OSError, ValueError):
        return {}
    return {str(canal): dict(valores) for canal, valores in bruto.items() if isinstance(valores, dict)}


def calcular_taxas_venda_por_sku(vendas: pd.DataFrame, taxas_canais: dict[str, dict[str, float]]) -> pd.DataFrame:
    """Custo de vender POR UNIDADE (comissão, tarifa fixa, frete pago pelo
    vendedor, taxa do marketplace) por SKU, média ponderada pela quantidade.

    Fonte por linha de venda: as colunas da própria planilha quando houver;
    senão, a configuração do canal; senão, desconhecido. `cobertura_taxas` =
    fração das unidades vendidas cujo custo de venda é conhecido — a margem
    só é chamada de líquida quando é 1 (100% das unidades)."""
    colunas = ["taxa_venda_unitaria", "cobertura_taxas"]
    if vendas.empty:
        return pd.DataFrame(columns=colunas)
    df = vendas[["sku", "canal", "quantidade", "preco_unitario"]].copy()
    explicitas = [
        c for c in ("taxa_marketplace", "comissao_percentual", "tarifa_fixa", "frete_vendedor") if c in vendas
    ]
    tem_explicita = pd.Series(False, index=df.index)
    taxa_explicita = pd.Series(0.0, index=df.index)
    for coluna in explicitas:
        valores = vendas[coluna]
        tem_explicita |= valores.notna()
        if coluna == "comissao_percentual":
            taxa_explicita += (valores.fillna(0) / 100) * df["preco_unitario"]
        else:
            taxa_explicita += valores.fillna(0)

    def _taxa_config(linha_canal: str, preco: float) -> float | None:
        conf = taxas_canais.get(linha_canal)
        if not conf:
            return None
        return (
            preco * float(conf.get("comissao_percentual", 0)) / 100
            + float(conf.get("tarifa_fixa", 0))
            + float(conf.get("frete_unitario", 0))
        )

    taxa_config = pd.Series(
        [_taxa_config(c, p) for c, p in zip(df["canal"], df["preco_unitario"], strict=False)],
        index=df.index,
        dtype="float64",
    )
    df["taxa"] = taxa_explicita.where(tem_explicita, taxa_config)
    df["conhecida"] = df["taxa"].notna()
    df["taxa_x_qtd"] = df["taxa"].fillna(0) * df["quantidade"]
    df["qtd_conhecida"] = df["quantidade"].where(df["conhecida"], 0)
    soma = df.groupby("sku")[["taxa_x_qtd", "qtd_conhecida", "quantidade"]].sum()
    resultado = pd.DataFrame(index=soma.index)
    resultado["taxa_venda_unitaria"] = (soma["taxa_x_qtd"] / soma["qtd_conhecida"]).where(soma["qtd_conhecida"] > 0)
    resultado["cobertura_taxas"] = (soma["qtd_conhecida"] / soma["quantidade"]).where(soma["quantidade"] > 0, 0.0)
    return resultado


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


def _fmt(valor: float, casas: int = 1) -> str:
    """Número no formato brasileiro, sem zeros inúteis (5,0 -> 5; 4,25 -> 4,25)."""
    texto = f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return texto.rstrip("0").rstrip(",") if "," in texto else texto


def _fmt_moeda(valor: float) -> str:
    return f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


@dataclass
class DecisaoCompra:
    ponto_pedido: float
    quantidade_sugerida: int
    urgencia: str
    custo_estimado_compra: float
    dias_cobertura_compra: float | None
    custo_mensalizado_compra: float
    rastreabilidade: dict


def _estoque_aproveitavel_com_full(
    disponivel_total: int,
    full_por_canal: dict | None,
    vendas_sku: pd.DataFrame,
    hoje: pd.Timestamp,
    velocidade: float,
    horizonte_dias: int,
) -> tuple[int, int | None, str | None]:
    """(estoque que entra na conta, unidades do Full aproveitadas, alerta).

    O Full de um canal só atende esse canal: dele conta no máximo a venda
    prevista do canal no horizonte da compra (venda do SKU × participação do
    canal nos últimos 30 dias). O resto não cobre os outros canais."""
    if not isinstance(full_por_canal, dict) or not full_por_canal:
        return disponivel_total, None, None
    full_total = sum(int(v) for v in full_por_canal.values())
    recentes = vendas_sku.loc[vendas_sku["data"] > hoje - pd.Timedelta(days=30)] if not vendas_sku.empty else vendas_sku
    por_canal = recentes.groupby("canal")["quantidade"].sum() if not recentes.empty else pd.Series(dtype=float)
    total_recente = float(por_canal.sum())
    aproveitado = 0
    sobras = []
    for canal, qtd_full in full_por_canal.items():
        participacao = float(por_canal.get(canal, 0.0)) / total_recente if total_recente > 0 else 0.0
        uso = min(int(qtd_full), math.floor(velocidade * participacao * horizonte_dias + _TOLERANCIA_CONTA))
        aproveitado += uso
        if qtd_full - uso > 0:
            sobras.append((canal, int(qtd_full), int(qtd_full) - uso))
    compartilhado = max(disponivel_total - full_total, 0)
    alerta = None
    if sobras:
        partes = "; ".join(
            f"{q} un no Full do {c}, das quais {s} não serão vendidas por ele em {horizonte_dias} dias"
            for c, q, s in sobras
        )
        alerta = (
            f"Estoque no Full só atende o próprio canal: {partes}. Essas unidades não cobrem os outros canais, "
            "por isso não entraram na conta da compra (considere transferir de volta ou rever o envio ao Full)."
        )
    return compartilhado + aproveitado, aproveitado, alerta


def decidir_compra(
    *,
    velocidade_referencia: float,
    media_30d: float,
    estoque_atual: int,
    estoque_em_transito: int,
    transito_chega_a_tempo: bool,
    cobertura_dias: float | None,
    cobertura_com_transito: float | None,
    lead_time_dias: int,
    estoque_seguranca: int,
    origem_seguranca: str | None,
    quantidade_minima_pedido: int,
    multiplo_caixa: int,
    custo_total_unitario: float,
    fornecedor: str | None,
    alerta_fornecedor: str | None,
    descartados: list[dict],
    prazo_pagamento_dias: int = 0,
    estoque_full_aproveitado: int | None = None,
) -> DecisaoCompra:
    """Decisão de compra de UM SKU — a única implementação, usada pela análise
    e pelos recálculos do chat (promoção planejada). Devolve também a
    rastreabilidade (item 17): os dados usados, cada passo da conta, a regra
    aplicada em texto e o fornecedor escolhido com as alternativas descartadas."""
    posicao = estoque_atual + estoque_em_transito
    multiplo = max(int(multiplo_caixa or 1), 1)
    ponto_pedido = calcular_ponto_pedido(velocidade_referencia, lead_time_dias, estoque_seguranca)
    quantidade = calcular_quantidade_sugerida(
        estoque_atual=posicao,
        velocidade_referencia=velocidade_referencia,
        ponto_pedido=ponto_pedido,
        estoque_seguranca=estoque_seguranca,
        quantidade_minima_pedido=quantidade_minima_pedido,
        lead_time_dias=lead_time_dias,
        multiplo_caixa=multiplo,
    )
    if fornecedor is None:  # nenhum fornecedor ativo: não há de quem comprar
        quantidade = 0
    urgencia = classificar_urgencia(
        estoque_atual=posicao if transito_chega_a_tempo else estoque_atual,
        velocidade_referencia=velocidade_referencia,
        cobertura_dias=cobertura_com_transito if transito_chega_a_tempo else cobertura_dias,
        lead_time_dias=lead_time_dias,
        ponto_pedido=ponto_pedido,
    )
    custo = quantidade * custo_total_unitario
    dias_cobertura_compra, custo_mensalizado = calcular_mensalizacao_compra(
        quantidade_sugerida=quantidade,
        velocidade_referencia=velocidade_referencia,
        custo_estimado_compra=custo,
    )

    horizonte = max(HORIZONTE_COBERTURA_ALVO_DIAS, lead_time_dias)
    necessidade = round(max(velocidade_referencia * horizonte + estoque_seguranca - posicao, 0.0), 6)
    apos_moq = math.ceil(max(necessidade, quantidade_minima_pedido)) if necessidade > 0 else 0
    apos_caixa = math.ceil(apos_moq / multiplo) * multiplo if apos_moq else 0
    pp = (
        f"ponto de pedido {_fmt(ponto_pedido)} (= {_fmt(velocidade_referencia, 2)}/dia × {lead_time_dias} dias de "
        f"lead time + {estoque_seguranca} de segurança)"
    )
    if fornecedor is None:
        regra = f"Sem fornecedor ativo: nenhuma compra sugerida ({alerta_fornecedor or 'cadastre um fornecedor'})."
    elif posicao > ponto_pedido + _TOLERANCIA_CONTA:
        regra = f"Posição de estoque {posicao} acima do {pp}: não comprar agora."
    else:
        regra = (
            f"Posição de estoque {posicao} (disponível {estoque_atual} + em trânsito {estoque_em_transito}) "
            f"no ou abaixo do {pp}: comprar. Necessidade = {_fmt(velocidade_referencia, 2)}/dia × {horizonte} dias "
            f"+ {estoque_seguranca} de segurança − {posicao} = {_fmt(necessidade)}; pedido mínimo "
            f"{quantidade_minima_pedido} → {apos_moq}; caixa com {multiplo} → {apos_caixa} unidades."
        )
    rastreabilidade = {
        "dados": {
            "venda_media_diaria_30d": round(media_30d, 4),
            "previsao_usada_por_dia": round(velocidade_referencia, 4),
            "estoque_disponivel": int(estoque_atual),
            "em_transito": int(estoque_em_transito),
            "posicao_estoque": int(posicao),
            "estoque_seguranca": int(estoque_seguranca),
            "origem_estoque_seguranca": origem_seguranca,
            "lead_time_dias": int(lead_time_dias),
            "quantidade_minima_pedido": int(quantidade_minima_pedido),
            "multiplo_caixa": multiplo,
            "custo_total_unitario": round(float(custo_total_unitario), 4),
            "prazo_pagamento_dias": int(prazo_pagamento_dias or 0),
            "estoque_full_aproveitado": estoque_full_aproveitado,
        },
        "calculo": {
            "ponto_pedido": round(ponto_pedido, 4),
            "horizonte_dias": horizonte,
            "necessidade_bruta": round(necessidade, 4),
            "apos_moq": apos_moq,
            "apos_multiplo_caixa": apos_caixa,
            "quantidade_sugerida": int(quantidade),
        },
        "regra": regra,
        "fornecedor_escolhido": fornecedor,
        "alerta_fornecedor": alerta_fornecedor,
        "alternativas_descartadas": list(descartados or []),
    }
    return DecisaoCompra(
        ponto_pedido=ponto_pedido,
        quantidade_sugerida=int(quantidade),
        urgencia=urgencia,
        custo_estimado_compra=custo,
        dias_cobertura_compra=dias_cobertura_compra,
        custo_mensalizado_compra=custo_mensalizado,
        rastreabilidade=rastreabilidade,
    )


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
    # Datas fortes (Black Friday, Natal, Dia das Mães...) que caem dentro do
    # horizonte de compra — o pedido feito hoje precisa chegar antes delas.
    eventos_proximos: list[dict] = field(default_factory=list)
    # Data da venda mais recente recebida (None sem vendas): é a data "dos
    # dados", mostrada no relatório no lugar da data de hoje.
    data_ultima_venda: pd.Timestamp | None = None


# Colunas de `resumo`, na ordem em que são montadas em `analisar_skus` —
# passadas explicitamente ao construir o DataFrame para que um `estoque`
# vazio (ex.: loja nova, ainda sem nenhum SKU cadastrado) produza um
# `resumo` vazio mas com as colunas certas, em vez de um DataFrame sem
# nenhuma coluna (que quebraria tanto a ordenação por urgência abaixo
# quanto `calcular_indicadores_financeiros`).
COLUNAS_RESUMO_SKU = [
    "sku",
    "classe_abc",
    "alertas",
    "produto",
    "categoria",
    "estoque_atual",
    "estoque_fisico",
    "estoque_reservado",
    "estoque_em_transito",
    "data_chegada_transito",
    "posicao_estoque",
    "cobertura_com_transito_dias",
    "estoque_full",
    "estoque_por_deposito",
    "estoque_minimo",
    "estoque_minimo_origem",
    "velocidade_7d_total",
    "velocidade_14d_total",
    "velocidade_30d_total",
    "velocidade_referencia",
    "media_30d",
    "piso_previsao",
    "origem_piso_previsao",
    "previsao_ajustada_pelo_piso",
    "velocidade_referencia_baseline",
    "previsao_demanda_diaria",
    "previsao_pessimista",
    "previsao_otimista",
    "confianca_previsao",
    "metodo_previsao",
    "fatores_previsao",
    "avisos_previsao",
    "lift_promocao_disponivel",
    "promocao_planejada_ativa",
    "cobertura_dias",
    "data_estimada_ruptura",
    "fornecedor_recomendado",
    "fornecedor_viavel",
    "alerta_fornecedor",
    "fornecedores_descartados",
    "custo_total_unitario",
    "lead_time_dias",
    "custo_unitario",
    "quantidade_minima_pedido",
    "multiplo_caixa",
    "ponto_pedido",
    "quantidade_sugerida",
    "custo_estimado_compra",
    "dias_cobertura_compra_sugerida",
    "custo_mensalizado_compra",
    "urgencia",
    "preco_venda_medio",
    "margem_estimada",
    "margem_bruta",
    "taxa_venda_unitaria",
    "margem_inclui_taxas",
    "margem_percentual",
    "n_fornecedores",
    "tem_multiplos_fornecedores",
    "valor_em_estoque_reais",
    "origem_custo_estoque",
    "valor_em_excesso_reais",
    "rastreabilidade",
]


def analisar_skus(
    vendas: pd.DataFrame,
    estoque: pd.DataFrame,
    fornecedores: pd.DataFrame,
    hoje: pd.Timestamp | None = None,
    eventos_comerciais: list[forecast.EventoComercial] | None = None,
) -> ResultadoAnalise:
    """Executa a análise completa por SKU. Todas as contas são feitas aqui; nenhuma
    chamada de rede ou de IA acontece neste módulo.

    `eventos_comerciais` (Fase 2, opcional): calendário comercial já
    carregado pelo chamador (ver `forecast.carregar_calendario_comercial`
    — a leitura do arquivo é responsabilidade de quem chama, nunca deste
    módulo, que continua sem nenhum I/O). Sem ele, nenhum fator de
    calendário é aplicado à previsão.
    """
    if hoje is None:
        hoje = (vendas["data"].max() + pd.Timedelta(days=1)) if not vendas.empty else pd.Timestamp.today().normalize()
    if pd.isna(hoje):
        # Auditoria de 10/11/2026: sem nenhuma venda válida, quem chamava
        # calculava "hoje" = última venda + 1 dia = vazio (NaT), e a conta
        # estourava lá no meio com um erro sem sentido para o usuário.
        raise ValueError("Sem data de referência para a análise: não há nenhuma venda com data válida.")

    velocidades = calcular_velocidade_vendas(vendas, hoje)

    # Pré-agrupar fornecedores e vendas por SKU uma única vez, em vez de
    # refiltrar o DataFrame inteiro a cada SKU dentro do loop abaixo —
    # isso trocava um custo O(n_skus × n_fornecedores + n_skus × n_vendas)
    # por O(n_fornecedores + n_vendas), essencial para rodar em segundos
    # com milhares de SKUs e dezenas de milhares de linhas de venda.
    fornecedores_por_sku = {sku: grupo for sku, grupo in fornecedores.groupby("sku")}
    vendas_por_sku = {sku: grupo for sku, grupo in vendas.groupby("sku")}
    # Preço médio ponderado de todos os SKUs de uma vez (antes: uma conta por
    # SKU, ~20% do tempo da análise). Mesma regra de calcular_preco_venda_medio.
    _receita = (vendas["quantidade"] * vendas["preco_unitario"]).groupby(vendas["sku"]).sum()
    _unidades = vendas.groupby("sku")["quantidade"].sum()
    preco_medio_por_sku = {sku: (float(_receita[sku]) / float(u) if u else None) for sku, u in _unidades.items()}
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
    taxas_por_sku = calcular_taxas_venda_por_sku(vendas, carregar_taxas_canais())

    # Previsão de demanda (Fase 2): substitui a média móvel como motor
    # principal das contas de reposição (cobertura, ponto de pedido,
    # quantidade sugerida, estoque de segurança por fallback) — a média
    # móvel continua calculada (ver `velocidade_referencia_baseline` no
    # resumo) como fallback automático (se a previsão falhar) e como base
    # de comparação, nunca removida. Pré-calculado em lote pelo mesmo
    # motivo de desempenho de todo o resto desta função.
    # `categoria` é opcional em estoque.csv (ver `ingest.DEFAULTS_ESTOQUE`);
    # quem chama `analisar_skus` diretamente (sem passar por `ingest.py`,
    # como os testes) pode não ter a coluna — nesse caso ninguém herda
    # fator sazonal de categoria, só da loja (ver `forecast.escolher_fator_sazonal`).
    categoria_por_sku = (
        dict(zip(estoque["sku"], estoque["categoria"], strict=False)) if "categoria" in estoque.columns else {}
    )
    contexto_previsao = forecast.calcular_contexto_previsao(vendas, categoria_por_sku, hoje, eventos_comerciais or [])
    # Item 10: série mais longa (até ~1 ano e 5 meses) para o seletor de método
    # por menor erro recente (`selecao_metodo`). A série de 180 dias da
    # previsão sai dela por fatia (mesmo corte), sem montar a tabela duas vezes.
    if SELECAO_METODO_LIGADA:
        series_longas_por_sku = forecast.construir_series_diarias_por_sku(
            vendas, hoje, janela_dias=selecao_metodo.JANELA_SERIE_DIAS
        )
        corte_curto = (hoje - pd.Timedelta(days=forecast.JANELA_DIAS_FORECAST_PADRAO)).normalize()
        na_janela = vendas["data"].ge(corte_curto) & vendas["data"].lt(hoje.normalize())
        series_diarias_por_sku = {
            sku: series_longas_por_sku[sku].iloc[-forecast.JANELA_DIAS_FORECAST_PADRAO :]
            for sku in vendas.loc[na_janela, "sku"].unique()
            if sku in series_longas_por_sku
        }
    else:
        series_longas_por_sku = {}
        series_diarias_por_sku = forecast.construir_series_diarias_por_sku(vendas, hoje)
    base_longa = (hoje - pd.Timedelta(days=selecao_metodo.JANELA_SERIE_DIAS)).normalize()
    evento_longo = forecast.mascara_dias_de_evento(
        pd.date_range(base_longa, periods=selecao_metodo.JANELA_SERIE_DIAS, freq="D"), eventos_comerciais or []
    )
    cache_fator_evento: dict[tuple, float] = {}
    dias_recentes = pd.date_range(hoje.normalize() - pd.Timedelta(days=max(JANELAS_DIAS)), periods=max(JANELAS_DIAS))
    dias_recentes_evento = forecast.mascara_dias_de_evento(dias_recentes, eventos_comerciais or [])

    linhas = []
    comparativos: dict[str, pd.DataFrame] = {}

    # Consultas por SKU em dicionário (não em DataFrame): ver tests/test_performance.py.
    velocidades_por_sku = velocidades.to_dict("index")
    velocidade_zero = {f"velocidade_{j}d_total": 0.0 for j in JANELAS_DIAS} | {"velocidade_referencia": 0.0}
    for item_estoque in estoque.itertuples(index=False):
        sku = item_estoque.sku
        fornecedores_sku = fornecedores_por_sku.get(sku)
        if fornecedores_sku is None or fornecedores_sku.empty:
            raise ValueError(f"SKU {sku} não possui fornecedor cadastrado.")

        vel_row = velocidades_por_sku.get(sku, velocidade_zero)
        velocidade_referencia_baseline = float(vel_row["velocidade_referencia"])

        # Disponível (físico − reservado, já somado por depósito em ingest).
        estoque_atual = int(item_estoque.estoque_atual)
        estoque_em_transito = int(getattr(item_estoque, "estoque_em_transito", 0) or 0)
        data_chegada_transito = getattr(item_estoque, "data_chegada_transito", pd.NaT)
        estoque_fisico = int(getattr(item_estoque, "estoque_fisico", estoque_atual) or 0)
        estoque_reservado = int(getattr(item_estoque, "estoque_reservado", 0) or 0)
        estoque_full = int(getattr(item_estoque, "estoque_full", 0) or 0)
        estoque_por_deposito = getattr(item_estoque, "estoque_por_deposito", None)
        if not isinstance(estoque_por_deposito, dict):
            estoque_por_deposito = {str(getattr(item_estoque, "deposito", "Não informado")): estoque_atual}
        # Posição de estoque = disponível + o que já está a caminho: é o que
        # decide se ainda é preciso comprar (não comprar de novo o que já foi
        # comprado e está chegando).
        posicao_estoque = estoque_atual + estoque_em_transito

        vendas_sku = vendas_por_sku.get(sku, vendas_vazio)
        categoria_sku = categoria_por_sku.get(sku)

        # Efeito de promoção (1.6): estimado sempre que a coluna opcional
        # 'em_promocao' existir (ver `forecast.estimar_lift_promocao` —
        # None instantaneamente quando a coluna não existe), mas NUNCA
        # aplicado aqui — só quando o comprador informa explicitamente uma
        # promoção planejada, pelo chat (`ai_report.aplicar_promocao_planejada`,
        # tool-use `informar_promocao_planejada`), que ajusta o payload já
        # calculado em vez de reprocessar esta análise.
        lift_promocao_disponivel = forecast.estimar_lift_promocao(vendas_sku)

        # Previsão de demanda (Fase 2) passa a ser a taxa diária usada em
        # todas as contas de reposição abaixo (cobertura, ponto de pedido,
        # quantidade sugerida, fallback de estoque de segurança) — a
        # análise nunca quebra por causa do motor novo: qualquer falha cai
        # de volta para a média móvel, sinalizada em `metodo_previsao`.
        try:
            previsao = forecast.prever_demanda_diaria(
                vendas_sku,
                hoje,
                categoria=categoria_sku,
                contexto=contexto_previsao,
                estoque_atual=float(estoque_atual),
                serie_diaria_precalculada=series_diarias_por_sku.get(sku),
                para_compra=True,
            )
            velocidade_referencia = previsao.previsao_central
        except Exception as exc:  # noqa: BLE001 — motor novo nunca pode derrubar a análise
            previsao = forecast.PrevisaoDemanda(
                previsao_central=velocidade_referencia_baseline,
                previsao_pessimista=velocidade_referencia_baseline,
                previsao_otimista=velocidade_referencia_baseline,
                confianca="baixa",
                metodo="media_movel_fallback_erro",
                fatores={},
                avisos=[f"previsão de demanda falhou ({exc}); usando média móvel"],
            )
            velocidade_referencia = velocidade_referencia_baseline

        # Piso da previsão (item 7 da auditoria). Regra de referência: venda
        # média diária = unidades dos últimos 30 dias ÷ 30. O motor de
        # previsão pode tratar uma alta recente como ponto fora da curva e
        # prever abaixo disso — o que leva a comprar de menos. Por isso:
        # - piso = média dos últimos 30 dias;
        # - alta sustentada (14 dias ≥ 1,2× a média de 30 E 7 dias sem recuar
        #   abaixo da média de 14): piso = média ponderada 7/14/30.
        # Simulação de 09/12/2026: a Black Friday nos últimos 7 dias virava
        # "alta sustentada" em 2/3 dos SKUs e inflava a compra. As médias do
        # piso ignoram os dias de evento do calendário.
        media_30d = float(vel_row["velocidade_30d_total"])
        serie_longa = series_longas_por_sku.get(sku)
        valores_longos = None
        if serie_longa is not None:
            valores_longos = np.zeros(selecao_metodo.JANELA_SERIE_DIAS)
            valores_longos[selecao_metodo.JANELA_SERIE_DIAS - len(serie_longa) :] = serie_longa.to_numpy(
                dtype="float64"
            )
            media_7d_piso, media_14d_piso, media_30d_piso = _medias_numpy(
                valores_longos[-max(JANELAS_DIAS) :], evento_longo[-max(JANELAS_DIAS) :]
            )
        else:
            media_7d_piso, media_14d_piso, media_30d_piso = _medias_sem_evento(
                series_diarias_por_sku.get(sku), dias_recentes, dias_recentes_evento
            )
        alta_sustentada = (
            media_30d_piso > 0 and media_14d_piso >= 1.2 * media_30d_piso and media_7d_piso >= 0.9 * media_14d_piso
        )
        piso_previsao = (
            sum(
                m * PESOS_VELOCIDADE_REFERENCIA[j]
                for j, m in zip(JANELAS_DIAS, (media_7d_piso, media_14d_piso, media_30d_piso), strict=True)
            )
            / sum(PESOS_VELOCIDADE_REFERENCIA.values())
            if alta_sustentada
            else media_30d_piso
        )
        origem_piso = "tendência (alta sustentada)" if alta_sustentada else "média dos últimos 30 dias"
        if dias_recentes_evento.any():
            origem_piso += " sem os dias de evento"
        # Croston já é a melhor estimativa para venda intermitente; o piso de
        # média recente pegava um pico isolado e comprava em excesso.
        previsao_ajustada_pelo_piso = previsao.metodo != "croston_sba" and velocidade_referencia < piso_previsao - 1e-9
        if previsao_ajustada_pelo_piso:
            velocidade_referencia = piso_previsao
        # Teto (auditoria independente de 10/11/2026): sem evento comercial na
        # janela, a taxa usada não passa de 1,25x a mesma base do piso — a
        # previsão sozinha chegava a 2,5x a média e comprava em excesso.
        teto_previsao = piso_previsao * FOLGA_TETO_PREVISAO
        if "evento" not in (previsao.fatores or {}) and velocidade_referencia > teto_previsao + 1e-9:
            previsao.avisos.append(
                f"previsão de {velocidade_referencia:.2f}/dia limitada a {teto_previsao:.2f}/dia "
                f"({FOLGA_TETO_PREVISAO:.2f}x a {origem_piso}) — sem evento comercial que justifique mais"
            )
            velocidade_referencia = teto_previsao

        # Eventos que caem no horizonte desta compra (Natal comprado em 01/12),
        # aplicados depois do piso/teto para não serem cortados por eles.
        horizonte_compra = max(HORIZONTE_COBERTURA_ALVO_DIAS, int(fornecedores_sku["lead_time_dias"].max()))
        fator_evento_compra, eventos_no_horizonte = forecast.fator_eventos_no_horizonte(
            hoje, horizonte_compra, categoria_sku, contexto_previsao
        )
        eventos_compra = [e for e in eventos_no_horizonte if not e.endswith("(sem histórico)")]
        for nome in sorted({e.removesuffix(" (sem histórico)") for e in eventos_no_horizonte} - set(eventos_compra)):
            previsao.avisos.append(
                f"'{nome}' cai no horizonte desta compra, mas não há histórico dessa data para estimar o efeito "
                "— previsão não ajustada; se o lojista informar quanto a venda sobe, use o reforço manual"
            )
        if eventos_compra and velocidade_referencia > 0 and previsao.metodo != "croston_sba":
            velocidade_referencia *= fator_evento_compra
            previsao.fatores["evento"] = ", ".join(eventos_compra)
            previsao.fatores["fator_evento"] = fator_evento_compra
            previsao.avisos.append(
                f"{', '.join(eventos_compra)} no horizonte de {horizonte_compra} dias da compra: "
                f"taxa ajustada em {fator_evento_compra:.2f}x (efeito medido no histórico da categoria)"
            )

        # Item 10 (G9): método do SKU escolhido pelo menor erro recente entre
        # médias de 12/4 semanas e o ano anterior; ver `selecao_metodo`. O
        # motor acima continua valendo quando não há histórico para avaliar.
        # (O motor recalculado em datas passadas como 4º candidato custava 2x
        # o tempo da análise e não mudou o erro no backtest — item10.md.)
        if valores_longos is not None and previsao.metodo != "media_movel_fallback_erro":
            try:
                deslocamento = selecao_metodo.JANELA_SERIE_DIAS - len(serie_longa)

                def _fator(origem, _c=categoria_sku, _h=horizonte_compra):
                    chave = (origem, _h, _c)
                    if chave not in cache_fator_evento:
                        f, nomes = forecast.fator_eventos_no_horizonte(origem, _h, _c, contexto_previsao)
                        reais = any(not n.endswith("(sem histórico)") for n in nomes)
                        cache_fator_evento[chave] = f if reais else 1.0
                    return cache_fator_evento[chave]

                escolha = selecao_metodo.escolher_arrays(
                    valores_longos,
                    evento_longo,
                    deslocamento,
                    base_longa,
                    _fator,
                    taxa_motor_hoje=velocidade_referencia,
                )
            except Exception as exc:  # noqa: BLE001 — o seletor nunca derruba a análise; fica o motor
                escolha = None
                previsao.avisos.append(
                    f"seleção de método por erro recente falhou ({type(exc).__name__}); usado o motor"
                )
            if escolha is not None:
                previsao.fatores["metodo_escolhido"] = escolha.metodo
                previsao.fatores["erros_recentes"] = escolha.erros
                # Piso e teto (1,25x) também limitam o método escolhido, na mesma
                # escala do fator de evento aplicado ao motor.
                if previsao.metodo != "croston_sba":
                    escala = fator_evento_compra if eventos_compra else 1.0
                    escolha.taxa_diaria = min(max(escolha.taxa_diaria, piso_previsao * escala), teto_previsao * escala)
                if escolha.metodo != "motor_alfred":
                    previsao.avisos.append(
                        f"taxa de {escolha.taxa_diaria:.2f}/dia pelo método de menor erro nas últimas "
                        f"{escolha.origens} datas: {selecao_metodo.NOMES[escolha.metodo]} "
                        f"(motor daria {velocidade_referencia:.2f}/dia)"
                    )
                    velocidade_referencia = escolha.taxa_diaria

        # Full (auditoria independente de 10/11/2026): o estoque de um Full só
        # atende o canal dele. Conta até o que esse canal vende no horizonte
        # da compra; o excesso não cobre os outros canais.
        estoque_total_disponivel = estoque_atual
        estoque_atual, estoque_full_aproveitado, alerta_full = _estoque_aproveitavel_com_full(
            estoque_total_disponivel,
            getattr(item_estoque, "estoque_full_por_canal", None),
            vendas_sku,
            hoje,
            velocidade_referencia,
            max(HORIZONTE_COBERTURA_ALVO_DIAS, int(fornecedores_sku["lead_time_dias"].max())),
        )
        posicao_estoque = estoque_atual + estoque_em_transito

        # Fornecedor (item 3 da auditoria): escolhido DEPOIS da previsão,
        # porque descartar quem chega depois da ruptura depende da cobertura.
        cobertura_para_fornecedor = calcular_cobertura(estoque_atual, velocidade_referencia)
        if estoque_em_transito > 0 and pd.notna(data_chegada_transito) and cobertura_para_fornecedor is not None:
            ruptura_sem_transito = hoje + pd.Timedelta(days=cobertura_para_fornecedor)
            if pd.Timestamp(data_chegada_transito) <= ruptura_sem_transito:
                cobertura_para_fornecedor = calcular_cobertura(posicao_estoque, velocidade_referencia)
        selecao = selecionar_fornecedor(fornecedores_sku, cobertura_para_fornecedor)
        fornecedor_recomendado = selecao.linha.to_dict()
        lead_time_dias = int(fornecedor_recomendado["lead_time_dias"])

        # Estoque de segurança: um valor manual informado pelo usuário em
        # estoque.csv (mesmo quando esse valor é 0 — uma decisão legítima de
        # "não quero buffer neste SKU") é sempre o override final, nunca
        # sobrescrito. Só quando a coluna está genuinamente ausente (pd.NA,
        # ver ingest.DEFAULTS_ESTOQUE) o Alfred calcula um valor — estatístico
        # quando há histórico de venda suficiente, ou pelo método de pico de
        # demanda como fallback (ver `escolher_metodo_estoque_seguranca`).
        if pd.notna(item_estoque.estoque_minimo):
            estoque_minimo = int(item_estoque.estoque_minimo)
            estoque_minimo_origem = "manual"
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

        cobertura_dias = calcular_cobertura(estoque_atual, velocidade_referencia)
        cobertura_com_transito = calcular_cobertura(posicao_estoque, velocidade_referencia)
        data_ruptura = calcular_data_ruptura(hoje, cobertura_dias)
        # O trânsito só afasta o risco de ruptura quando chega ANTES dela
        # (com data informada); sem data, conta para a compra mas não para a urgência.
        transito_chega_a_tempo = (
            estoque_em_transito > 0
            and pd.notna(data_chegada_transito)
            and (data_ruptura is None or pd.Timestamp(data_chegada_transito) <= data_ruptura)
        )
        decisao = decidir_compra(
            velocidade_referencia=velocidade_referencia,
            media_30d=media_30d,
            estoque_atual=estoque_atual,
            estoque_em_transito=estoque_em_transito,
            transito_chega_a_tempo=bool(transito_chega_a_tempo),
            cobertura_dias=cobertura_dias,
            cobertura_com_transito=cobertura_com_transito,
            lead_time_dias=lead_time_dias,
            estoque_seguranca=estoque_minimo,
            origem_seguranca=estoque_minimo_origem,
            quantidade_minima_pedido=int(fornecedor_recomendado["quantidade_minima_pedido"]),
            multiplo_caixa=int(fornecedor_recomendado.get("multiplo_caixa", 1) or 1),
            custo_total_unitario=selecao.custo_total_unitario,
            fornecedor=selecao.nome,
            alerta_fornecedor=selecao.alerta,
            descartados=selecao.descartados,
            prazo_pagamento_dias=int(fornecedor_recomendado.get("prazo_pagamento_dias", 0) or 0),
            estoque_full_aproveitado=estoque_full_aproveitado,
        )
        ponto_pedido = decisao.ponto_pedido
        quantidade_sugerida = decisao.quantidade_sugerida
        urgencia = decisao.urgencia

        # Margem (item 5): bruta = preço médio − custo total de compra;
        # líquida = bruta − custo de vender (comissão, tarifa, frete) por
        # unidade. Só é chamada de líquida quando o custo de vender de 100%
        # das unidades vendidas é conhecido; senão fica bruta e marcada.
        preco_venda_medio = preco_medio_por_sku.get(sku)
        margem_bruta = preco_venda_medio - selecao.custo_total_unitario if preco_venda_medio is not None else None
        taxa_venda_unitaria = None
        margem_inclui_taxas = False
        if sku in taxas_por_sku.index:
            cobertura_taxas = float(taxas_por_sku.at[sku, "cobertura_taxas"])
            taxa = taxas_por_sku.at[sku, "taxa_venda_unitaria"]
            if pd.notna(taxa):
                taxa_venda_unitaria = float(taxa)
            margem_inclui_taxas = taxa_venda_unitaria is not None and cobertura_taxas >= 0.999
        margem_estimada = (
            margem_bruta - taxa_venda_unitaria if (margem_bruta is not None and margem_inclui_taxas) else margem_bruta
        )
        margem_percentual = (
            margem_estimada / preco_venda_medio if margem_estimada is not None and preco_venda_medio else None
        )

        custo_estimado_compra = decisao.custo_estimado_compra
        dias_cobertura_compra = decisao.dias_cobertura_compra
        custo_mensalizado_compra = decisao.custo_mensalizado_compra

        tem_multiplos_fornecedores = len(fornecedores_sku) > 1
        if tem_multiplos_fornecedores:
            comparativos[sku] = comparar_fornecedores(fornecedores_sku, preco_venda_medio)

        # Capital imobilizado (Fase 1, item 6): dinheiro já parado no estoque
        # atual deste SKU, independente de qualquer compra sugerida.
        # valor_em_excesso_reais isola a parte desse capital que está
        # especificamente em itens sem giro ("Excesso") — os outros status
        # (Crítico/Atenção/OK/Sem Giro) têm capital imobilizado, mas não é
        # capital PARADO no sentido de "devia ter sido vendido e não foi".
        custo_estoque = getattr(item_estoque, "custo_medio_estoque", None)
        if custo_estoque is not None and pd.notna(custo_estoque) and custo_estoque > 0:
            # Custo que a empresa pagou (planilha de estoque) — mais fiel para o
            # dinheiro parado do que o preço de hoje do fornecedor.
            valor_em_estoque_reais = estoque_total_disponivel * float(custo_estoque)
            origem_custo_estoque = "planilha de estoque"
        else:
            valor_em_estoque_reais = estoque_total_disponivel * float(fornecedor_recomendado["custo_unitario"])
            origem_custo_estoque = "fornecedor"
        valor_em_excesso_reais = valor_em_estoque_reais if urgencia == "Excesso" else 0.0

        classe_abc_sku = classes_abc_por_sku.get(sku, "C")
        alertas_sku: list[str] = []
        if selecao.alerta:
            alertas_sku.append(selecao.alerta)
        if alerta_full:
            alertas_sku.append(alerta_full)
        negativo = int(getattr(item_estoque, "estoque_negativo_informado", 0) or 0)
        if negativo < 0:
            alertas_sku.append(
                f"Estoque negativo no sistema de origem ({negativo} un), considerado 0: houve venda acima do "
                "estoque — confira o cadastro e se há pedido sem produto para entregar."
            )
        n_ativos = int(fornecedores_sku["ativo"].astype(bool).sum())
        if classe_abc_sku == "A" and n_ativos <= 1:
            alertas_sku.append(
                "Curva A com um só fornecedor ativo: cadastre um fornecedor alternativo — se ele atrasar "
                "ou faltar, não há reposição para um dos produtos que mais faturam."
            )
        calculo = decisao.rastreabilidade["calculo"]
        if (
            quantidade_sugerida > 0
            and dias_cobertura_compra is not None
            and dias_cobertura_compra > DIAS_ALERTA_EXCESSO_POR_MINIMO
            and quantidade_sugerida > math.ceil(calculo["necessidade_bruta"])
        ):
            alertas_sku.append(
                f"O pedido mínimo/caixa de {selecao.nome} obriga a comprar {quantidade_sugerida} un, quando a "
                f"necessidade é de {math.ceil(calculo['necessidade_bruta'])} un: a compra cobre "
                f"{dias_cobertura_compra:.0f} dias de venda (R$ {_fmt_moeda(custo_estimado_compra)} parados). "
                "Negocie um pedido menor ou procure outro fornecedor."
            )
        if estoque_em_transito > 0 and pd.isna(data_chegada_transito):
            alertas_sku.append(
                f"{estoque_em_transito} unidades em trânsito sem data prevista de chegada: confirme a data "
                "com o fornecedor (sem ela o risco de ruptura não é reduzido)."
            )

        linhas.append(
            {
                "sku": sku,
                "classe_abc": classe_abc_sku,
                "alertas": alertas_sku,
                "produto": item_estoque.produto,
                "categoria": categoria_sku,
                "estoque_atual": estoque_total_disponivel,
                "estoque_fisico": estoque_fisico,
                "estoque_reservado": estoque_reservado,
                "estoque_em_transito": estoque_em_transito,
                "data_chegada_transito": data_chegada_transito if pd.notna(data_chegada_transito) else None,
                "posicao_estoque": posicao_estoque,
                "cobertura_com_transito_dias": cobertura_com_transito,
                "estoque_full": estoque_full,
                "estoque_por_deposito": estoque_por_deposito,
                "estoque_minimo": estoque_minimo,
                "estoque_minimo_origem": estoque_minimo_origem,
                "velocidade_7d_total": float(vel_row["velocidade_7d_total"]),
                "velocidade_14d_total": float(vel_row["velocidade_14d_total"]),
                "velocidade_30d_total": float(vel_row["velocidade_30d_total"]),
                "velocidade_referencia": velocidade_referencia,
                "media_30d": round(media_30d, 4),
                "piso_previsao": round(piso_previsao, 4),
                "origem_piso_previsao": origem_piso,
                "previsao_ajustada_pelo_piso": previsao_ajustada_pelo_piso,
                "velocidade_referencia_baseline": velocidade_referencia_baseline,
                "previsao_demanda_diaria": previsao.previsao_central,
                "previsao_pessimista": previsao.previsao_pessimista,
                "previsao_otimista": previsao.previsao_otimista,
                "confianca_previsao": previsao.confianca,
                "metodo_previsao": previsao.metodo,
                "fatores_previsao": previsao.fatores,
                "avisos_previsao": previsao.avisos,
                "lift_promocao_disponivel": lift_promocao_disponivel,
                "promocao_planejada_ativa": False,
                "cobertura_dias": cobertura_dias,
                "data_estimada_ruptura": data_ruptura,
                "fornecedor_recomendado": selecao.nome,
                "fornecedor_viavel": selecao.viavel,
                "alerta_fornecedor": selecao.alerta,
                "fornecedores_descartados": selecao.descartados,
                "custo_total_unitario": selecao.custo_total_unitario,
                "lead_time_dias": lead_time_dias,
                "custo_unitario": float(fornecedor_recomendado["custo_unitario"]),
                "quantidade_minima_pedido": int(fornecedor_recomendado["quantidade_minima_pedido"]),
                "multiplo_caixa": int(fornecedor_recomendado.get("multiplo_caixa", 1) or 1),
                "ponto_pedido": ponto_pedido,
                "quantidade_sugerida": quantidade_sugerida,
                "custo_estimado_compra": custo_estimado_compra,
                "dias_cobertura_compra_sugerida": dias_cobertura_compra,
                "custo_mensalizado_compra": custo_mensalizado_compra,
                "urgencia": urgencia,
                "preco_venda_medio": preco_venda_medio,
                "margem_estimada": margem_estimada,
                "margem_bruta": margem_bruta,
                "taxa_venda_unitaria": taxa_venda_unitaria,
                "margem_inclui_taxas": margem_inclui_taxas,
                "margem_percentual": margem_percentual,
                "n_fornecedores": len(fornecedores_sku),
                "tem_multiplos_fornecedores": tem_multiplos_fornecedores,
                "valor_em_estoque_reais": valor_em_estoque_reais,
                "origem_custo_estoque": origem_custo_estoque,
                "valor_em_excesso_reais": valor_em_excesso_reais,
                "rastreabilidade": decisao.rastreabilidade,
            }
        )

    ordem_urgencia = {"Crítico": 0, "Atenção": 1, "OK": 2, "Excesso": 3, "Sem Giro": 4}
    resumo = pd.DataFrame(linhas, columns=COLUNAS_RESUMO_SKU)
    if not resumo.empty:
        # Mesma urgência: curva A antes de B antes de C (regra de referência:
        # produto que mais fatura nunca pode faltar), depois menor cobertura.
        resumo["_ordem_urgencia"] = resumo["urgencia"].map(ordem_urgencia)
        resumo["_ordem_abc"] = resumo["classe_abc"].map({"A": 0, "B": 1, "C": 2}).fillna(2)
        resumo = (
            resumo.sort_values(["_ordem_urgencia", "_ordem_abc", "cobertura_dias"], na_position="last", kind="stable")
            .drop(columns=["_ordem_urgencia", "_ordem_abc"])
            .reset_index(drop=True)
        )

    financeiro = calcular_indicadores_financeiros(vendas, resumo)

    maior_lead_time = int(resumo["lead_time_dias"].max()) if not resumo.empty else 0
    eventos_proximos = listar_eventos_proximos(
        eventos_comerciais or [], hoje, maior_lead_time + HORIZONTE_COBERTURA_ALVO_DIAS
    )

    return ResultadoAnalise(
        resumo=resumo,
        comparativo_fornecedores=comparativos,
        financeiro=financeiro,
        eventos_proximos=eventos_proximos,
        data_ultima_venda=(vendas["data"].max().normalize() if not vendas.empty else None),
    )


def listar_eventos_proximos(
    eventos: list[forecast.EventoComercial], hoje: pd.Timestamp, horizonte_dias: int
) -> list[dict]:
    """Eventos do calendário comercial entre hoje e hoje + horizonte (maior
    lead time + 30 dias), com os dias que faltam — para o relatório alertar
    que o pedido feito agora precisa chegar antes da data forte."""
    proximos = []
    for evento in eventos:
        for ano in (hoje.year, hoje.year + 1):
            data = forecast.data_do_evento(evento, ano)
            if data is None:
                continue
            dias = int((data.normalize() - hoje.normalize()).days)
            if 0 <= dias <= horizonte_dias:
                proximos.append({"nome": evento.nome, "data": data.date().isoformat(), "dias_ate": dias})
    return sorted(proximos, key=lambda e: e["dias_ate"])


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
    custo_aquisicao = custo_produto * (1 + frete_entrada_percentual / 100 + impostos_compra_percentual / 100)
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
        custos_reais_por_unidade / (1 - soma_percentuais_sem_margem) if soma_percentuais_sem_margem < 1 else None
    )

    lucro_reais_por_unidade = (
        preco_venda - custos_reais_por_unidade - preco_venda * (despesas_percentual + comissao_percentual) / 100
    )

    return {
        "custo_aquisicao_reais": custo_aquisicao,
        "custos_reais_por_unidade": custos_reais_por_unidade,
        "soma_percentuais": soma_percentuais * 100,
        "preco_venda_reais": preco_venda,
        "preco_minimo_reais": preco_minimo,
        "lucro_reais_por_unidade": lucro_reais_por_unidade,
        "margem_desejada_percentual": margem_desejada_percentual,
    }


def calcular_classe_xyz(demanda_por_periodo: dict[str, list[float]]) -> dict[str, dict]:
    """Curva XYZ pela variabilidade da demanda (coeficiente de variação =
    desvio-padrão populacional ÷ média): X ≤ 0,5 (estável), Y ≤ 1,0
    (variável), Z > 1,0 (errática). Sem média positiva: Z (sem demanda
    regular). Use junto com a ABC: AX é o mais previsível e valioso."""
    resultado: dict[str, dict] = {}
    for sku, serie in demanda_por_periodo.items():
        valores = np.asarray([float(v) for v in serie], dtype="float64")
        media = float(valores.mean()) if valores.size else 0.0
        cv = float(valores.std() / media) if media > 0 else None
        classe = "Z" if cv is None or cv > 1.0 else ("Y" if cv > 0.5 else "X")
        resultado[sku] = {"classe": classe, "cv": None if cv is None else round(cv, 2)}
    return resultado
