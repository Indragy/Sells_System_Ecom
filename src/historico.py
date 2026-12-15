"""
Histórico persistente de pedidos e motor de agregação por período.

Duas responsabilidades bem separadas, de propósito:

  1. Agregação pura (calcular_metricas_periodo, limites_*, consultar_periodo):
     funções determinísticas sobre um DataFrame em memória, sem nenhum I/O —
     100% testáveis com pandas puro, seguindo a mesma filosofia de
     src/analysis.py ("todo número é calculado em Python, nunca pela IA").
     Estas funções não sabem nem precisam saber que existe um banco de dados.

  2. Persistência (upsert_pedidos, buscar_historico_completo): fala com o
     Postgres do Supabase via o cliente oficial, para manter um histórico de
     pedidos que sobrevive entre uploads diferentes (dedup por id_pedido,
     nunca sobrescrito — cada upload faz upsert, preservando tudo que já foi
     importado antes).

Se as variáveis de ambiente SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY não
estiverem configuradas, as funções de persistência levantam
`HistoricoIndisponivel` em vez de quebrar em algum erro de conexão — o
histórico persistente é um recurso ADICIONAL; o restante do sistema (ingest,
analysis, chat) continua funcionando 100% sem banco de dados nenhum, como
sempre funcionou.
"""

from __future__ import annotations

import hashlib
import os
import threading
from collections.abc import Callable
from dataclasses import dataclass

import pandas as pd

from ingest import STATUS_VENDA_VALIDOS_NORMALIZADOS

# ---------------------------------------------------------------------------
# 1. Limites de período (janelas móveis e períodos de calendário)
# ---------------------------------------------------------------------------

# Janelas móveis: [referência - N dias, referência), mesma convenção de
# calcular_velocidade_vendas em analysis.py (>= início, < fim).
JANELAS_MOVEIS_DIAS: dict[str, int] = {
    "ultimos_7_dias": 7,
    "ultimos_30_dias": 30,
    "ultimos_90_dias": 90,
    "ultimos_180_dias": 180,
    "ultimos_365_dias": 365,
}


def limites_janela_movel(referencia: pd.Timestamp, dias: int) -> tuple[pd.Timestamp, pd.Timestamp]:
    fim = pd.Timestamp(referencia).normalize()
    inicio = fim - pd.Timedelta(days=dias)
    return inicio, fim


def limites_semana(referencia: pd.Timestamp) -> tuple[pd.Timestamp, pd.Timestamp]:
    """Semana ISO: segunda-feira a domingo (fim exclusivo = próxima segunda)."""
    referencia = pd.Timestamp(referencia).normalize()
    inicio = referencia - pd.Timedelta(days=referencia.weekday())
    fim = inicio + pd.Timedelta(days=7)
    return inicio, fim


def limites_mes(referencia: pd.Timestamp) -> tuple[pd.Timestamp, pd.Timestamp]:
    referencia = pd.Timestamp(referencia).normalize()
    inicio = referencia.replace(day=1)
    fim = inicio + pd.DateOffset(months=1)
    return inicio, pd.Timestamp(fim)


def limites_trimestre(referencia: pd.Timestamp) -> tuple[pd.Timestamp, pd.Timestamp]:
    referencia = pd.Timestamp(referencia).normalize()
    mes_inicio_trimestre = ((referencia.month - 1) // 3) * 3 + 1
    inicio = pd.Timestamp(year=referencia.year, month=mes_inicio_trimestre, day=1)
    fim = inicio + pd.DateOffset(months=3)
    return inicio, pd.Timestamp(fim)


def limites_semestre(referencia: pd.Timestamp) -> tuple[pd.Timestamp, pd.Timestamp]:
    referencia = pd.Timestamp(referencia).normalize()
    mes_inicio_semestre = 1 if referencia.month <= 6 else 7
    inicio = pd.Timestamp(year=referencia.year, month=mes_inicio_semestre, day=1)
    fim = inicio + pd.DateOffset(months=6)
    return inicio, pd.Timestamp(fim)


def limites_ano(referencia: pd.Timestamp) -> tuple[pd.Timestamp, pd.Timestamp]:
    referencia = pd.Timestamp(referencia).normalize()
    inicio = pd.Timestamp(year=referencia.year, month=1, day=1)
    fim = pd.Timestamp(year=referencia.year + 1, month=1, day=1)
    return inicio, fim


def _referencia_periodo_anterior(
    referencia: pd.Timestamp, limites_periodo_atual: Callable[[pd.Timestamp], tuple[pd.Timestamp, pd.Timestamp]]
) -> pd.Timestamp:
    """Um dia antes do início do período atual sempre cai dentro do período
    imediatamente anterior — funciona igual para semana, mês, trimestre,
    semestre e ano, sem precisar de uma regra de subtração por tipo."""
    inicio_atual, _ = limites_periodo_atual(referencia)
    return inicio_atual - pd.Timedelta(days=1)


LimitesFn = Callable[[pd.Timestamp], tuple[pd.Timestamp, pd.Timestamp]]

PERIODOS_NOMEADOS: dict[str, LimitesFn] = {
    **{
        nome: (lambda referencia, _dias=dias: limites_janela_movel(referencia, _dias))
        for nome, dias in JANELAS_MOVEIS_DIAS.items()
    },
    "semana_atual": limites_semana,
    "semana_anterior": lambda referencia: limites_semana(_referencia_periodo_anterior(referencia, limites_semana)),
    "mes_atual": limites_mes,
    "mes_anterior": lambda referencia: limites_mes(_referencia_periodo_anterior(referencia, limites_mes)),
    "trimestre_atual": limites_trimestre,
    "trimestre_anterior": lambda referencia: limites_trimestre(
        _referencia_periodo_anterior(referencia, limites_trimestre)
    ),
    "semestre_atual": limites_semestre,
    "semestre_anterior": lambda referencia: limites_semestre(
        _referencia_periodo_anterior(referencia, limites_semestre)
    ),
    "ano_atual": limites_ano,
    "ano_anterior": lambda referencia: limites_ano(_referencia_periodo_anterior(referencia, limites_ano)),
}


# ---------------------------------------------------------------------------
# 2. Métricas por período
# ---------------------------------------------------------------------------

# "sem_status" (planilha sem coluna de status) conta como venda válida, para
# não mudar o comportamento de quem nunca informou status de pedido.
_STATUS_CONSIDERADOS_VENDA = STATUS_VENDA_VALIDOS_NORMALIZADOS | {"sem_status"}


def _metricas_zeradas() -> dict:
    return {
        "n_pedidos_total": 0,
        "n_pedidos_validos": 0,
        "n_pedidos_cancelados_ou_devolvidos": 0,
        "taxa_cancelamento_percentual": None,
        "faturamento_total": 0.0,
        "unidades_total": 0.0,
        "ticket_medio": None,
        "por_canal": {},
        "por_categoria": {},
        "por_sku": {},
        "despesas_total": None,
        "lucro_bruto_total": None,
        "margem_bruta_percentual": None,
        "despesas_estimativa_parcial": False,
    }


def _agrupar_metricas(validos: pd.DataFrame, coluna: str) -> dict:
    if coluna not in validos.columns or validos.empty:
        return {}
    resultado = {}
    for chave, grupo in validos.groupby(coluna, dropna=True):
        resultado[str(chave)] = {
            "faturamento": float((grupo["quantidade"] * grupo["preco_unitario"]).sum()),
            "unidades": float(grupo["quantidade"].sum()),
            "pedidos": int(len(grupo)),
        }
    return resultado


def _calcular_despesas_e_lucro(validos: pd.DataFrame) -> dict:
    """Despesas e lucro bruto ESTIMADOS a partir de `custo_total_estimado`
    (quantidade × custo médio do SKU entre os fornecedores da planilha
    enviada junto com aquela venda — ver `preparar_pedidos_para_upsert`).

    É sempre uma estimativa, nunca um valor contábil exato: não existe (nem
    faz parte do escopo deste sistema) rastreamento de despesas operacionais
    reais — só o custo de reposição do produto vendido (CMV/COGS estimado).
    Pedidos sem nenhum fornecedor cadastrado na época do upload ficam sem
    custo conhecido (coluna `custo_total_estimado` nula) e são simplesmente
    excluídos da conta — nunca estimados com um valor inventado.

    Quando NENHUM pedido do período tem custo conhecido, devolve tudo como
    None (não dá pra dizer nada). Quando só PARTE dos pedidos tem custo
    conhecido, calcula despesas/lucro só sobre esse subconjunto (nunca
    subtrai despesas de um subconjunto do faturamento de outro) e sinaliza
    `despesas_estimativa_parcial=True`, para a interface avisar que é uma
    estimativa parcial, não o total do período.
    """
    if "custo_total_estimado" not in validos.columns:
        return {
            "despesas_total": None,
            "lucro_bruto_total": None,
            "margem_bruta_percentual": None,
            "despesas_estimativa_parcial": False,
        }

    tem_custo = validos["custo_total_estimado"].notna()
    if not tem_custo.any():
        return {
            "despesas_total": None,
            "lucro_bruto_total": None,
            "margem_bruta_percentual": None,
            "despesas_estimativa_parcial": False,
        }

    com_custo = validos.loc[tem_custo]
    despesas_total = float(com_custo["custo_total_estimado"].sum())
    faturamento_com_custo_conhecido = float((com_custo["quantidade"] * com_custo["preco_unitario"]).sum())
    lucro_bruto_total = faturamento_com_custo_conhecido - despesas_total
    margem_bruta_percentual = (
        (lucro_bruto_total / faturamento_com_custo_conhecido) * 100 if faturamento_com_custo_conhecido > 0 else None
    )

    return {
        "despesas_total": despesas_total,
        "lucro_bruto_total": lucro_bruto_total,
        "margem_bruta_percentual": margem_bruta_percentual,
        "despesas_estimativa_parcial": not bool(tem_custo.all()),
    }


def calcular_metricas_periodo(pedidos_periodo: pd.DataFrame) -> dict:
    """Métricas de um período a partir de TODOS os pedidos daquele intervalo
    de datas (incluindo cancelados/devolvidos), exigindo a coluna
    `status_normalizado` (ver `ingest._status_normalizado` /
    `ler_vendas_completa`). Faturamento, unidades e ticket médio usam só
    pedidos válidos (entregue/em_transito/sem_status); a taxa de cancelamento
    usa todos os pedidos do período. Despesas/lucro bruto são estimados
    (ver `_calcular_despesas_e_lucro`) e podem vir `None` quando nenhum
    pedido do período tem custo de fornecedor conhecido.
    """
    total_pedidos = len(pedidos_periodo)
    if total_pedidos == 0:
        return _metricas_zeradas()

    mascara_validos = pedidos_periodo["status_normalizado"].isin(_STATUS_CONSIDERADOS_VENDA)
    validos = pedidos_periodo.loc[mascara_validos]
    n_pedidos_validos = len(validos)
    n_cancelados_ou_devolvidos = total_pedidos - n_pedidos_validos

    faturamento_total = float((validos["quantidade"] * validos["preco_unitario"]).sum())
    unidades_total = float(validos["quantidade"].sum())
    ticket_medio = faturamento_total / n_pedidos_validos if n_pedidos_validos > 0 else None

    return {
        "n_pedidos_total": total_pedidos,
        "n_pedidos_validos": n_pedidos_validos,
        "n_pedidos_cancelados_ou_devolvidos": n_cancelados_ou_devolvidos,
        "taxa_cancelamento_percentual": (n_cancelados_ou_devolvidos / total_pedidos) * 100,
        "faturamento_total": faturamento_total,
        "unidades_total": unidades_total,
        "ticket_medio": ticket_medio,
        "por_canal": _agrupar_metricas(validos, "canal"),
        "por_categoria": _agrupar_metricas(validos, "categoria"),
        "por_sku": _agrupar_metricas(validos, "sku"),
        **_calcular_despesas_e_lucro(validos),
    }


def consultar_periodo(pedidos: pd.DataFrame, nome_periodo: str, referencia: pd.Timestamp) -> dict:
    """Filtra `pedidos` (todos os pedidos, com `status_normalizado`) pelo
    período nomeado (ver PERIODOS_NOMEADOS) e calcula as métricas. `pedidos`
    deve ter uma coluna `data` (datetime)."""
    if nome_periodo not in PERIODOS_NOMEADOS:
        raise ValueError(f"Período desconhecido: {nome_periodo!r}. Opções: {sorted(PERIODOS_NOMEADOS)}")

    inicio, fim = PERIODOS_NOMEADOS[nome_periodo](referencia)
    pedidos_periodo = pedidos.loc[(pedidos["data"] >= inicio) & (pedidos["data"] < fim)]

    metricas = calcular_metricas_periodo(pedidos_periodo)
    metricas["periodo"] = nome_periodo
    metricas["inicio"] = inicio.date().isoformat()
    metricas["fim"] = (fim - pd.Timedelta(days=1)).date().isoformat()
    return metricas


def serie_mensal(pedidos: pd.DataFrame, meses: int, referencia: pd.Timestamp) -> list[dict]:
    """Série temporal com as métricas de `calcular_metricas_periodo` para cada
    um dos `meses` meses de calendário mais recentes, terminando no mês de
    `referencia` (incluso). Usado para o gráfico de tendência do dashboard —
    função pura, sem I/O, testável do mesmo jeito que `calcular_metricas_periodo`.

    Sempre devolve exatamente `meses` pontos, um por mês, na ordem cronológica
    (mais antigo primeiro) — um mês sem nenhum pedido aparece com métricas
    zeradas (ver `_metricas_zeradas`), nunca é omitido, para o gráfico manter
    o eixo do tempo contínuo mesmo com buracos nos dados.
    """
    pontos = []
    mes_referencia = pd.Timestamp(referencia).normalize().replace(day=1)
    for deslocamento in range(meses - 1, -1, -1):
        mes_alvo = mes_referencia - pd.DateOffset(months=deslocamento)
        inicio, fim = limites_mes(mes_alvo)
        pedidos_mes = pedidos.loc[(pedidos["data"] >= inicio) & (pedidos["data"] < fim)]

        metricas = calcular_metricas_periodo(pedidos_mes)
        metricas["mes"] = inicio.strftime("%Y-%m")
        pontos.append(metricas)
    return pontos


def filtrar_por_data(pedidos: pd.DataFrame, desde: pd.Timestamp | None, ate: pd.Timestamp | None) -> pd.DataFrame:
    """Filtra `pedidos` (precisa ter a coluna `data`) pelo intervalo
    [desde, ate], inclusivo dos dois lados. Qualquer um dos dois pode ser
    None para não limitar aquele lado — os dois None devolve `pedidos` sem
    alteração. Usado pelo dashboard para restringir a um período escolhido
    pelo usuário, em vez de sempre somar o histórico inteiro."""
    resultado = pedidos
    if desde is not None:
        resultado = resultado.loc[resultado["data"] >= desde]
    if ate is not None:
        # `ate` é uma data (meia-noite); soma quase um dia inteiro para
        # incluir todos os pedidos daquele último dia, não só os de 00:00.
        fim_do_dia = pd.Timestamp(ate).normalize() + pd.Timedelta(hours=23, minutes=59, seconds=59)
        resultado = resultado.loc[resultado["data"] <= fim_do_dia]
    return resultado


# ---------------------------------------------------------------------------
# 3. Persistência (Supabase) — dedup por id_pedido, upsert incremental
# ---------------------------------------------------------------------------


class HistoricoIndisponivel(Exception):
    """SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY não configuradas. O histórico
    persistente é opcional — o restante do sistema não depende dele."""


@dataclass
class ResultadoUpsert:
    linhas_recebidas: int
    linhas_novas: int
    linhas_atualizadas: int


def _gerar_id_pedido_sintetico(linha: pd.Series) -> str:
    """Quando a planilha não traz um identificador de pedido, gera um id
    estável a partir do conteúdo da linha (data, sku, canal, quantidade,
    preço) — a mesma venda reimportada de novo produz o mesmo id (dedup),
    mas isso NÃO distingue dois pedidos genuinamente idênticos (mesmo sku,
    canal, data, quantidade e preço) feitos por acaso no mesmo dia; para
    dedup exato, a planilha precisa trazer um identificador de pedido real."""
    chave = f"{linha['data'].date()}|{linha['sku']}|{linha['canal']}|{linha['quantidade']}|{linha['preco_unitario']}"
    return "sint_" + hashlib.sha256(chave.encode("utf-8")).hexdigest()[:24]


def _formatar_id_pedido(valor) -> str:
    """O pandas lê `id_pedido` como float64 (não int64) assim que QUALQUER
    linha da coluna estiver vazia — mesmo que o resto seja todo numérico
    inteiro — porque NaN exige ponto flutuante. Sem isso, o mesmo pedido
    real (ex.: id 123) vira "123" num upload e "123.0" no próximo, só
    porque outra linha ficou em branco dessa vez — quebrando a deduplicação
    por id_pedido (o objetivo inteiro desse campo) e inflando o histórico
    com pedidos duplicados."""
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    return str(valor).strip()


def _valor_ou_none(valor):
    """`NaN` (célula vazia em coluna opcional, ex.: produto/categoria/status
    sem preenchimento em algumas linhas) não é JSON válido — o cliente do
    Supabase falha ao enviar o lote inteiro pro Postgrest se um valor assim
    for incluído, e esse erro ficava engolido pelo `except Exception: pass`
    em api/index.py, derrubando o upsert inteiro em silêncio sem avisar
    ninguém. Converte explicitamente para None (JSON válido) antes de montar
    o registro."""
    return None if pd.isna(valor) else valor


def preparar_pedidos_para_upsert(
    pedidos_completos: pd.DataFrame, custos_por_sku: dict[str, float] | None = None
) -> list[dict]:
    """Converte o DataFrame de `ler_vendas_completa` em registros prontos
    para upsert na tabela `pedidos_historico` (id_pedido real ou sintético).

    `custos_por_sku` (opcional): mapa SKU -> custo unitário médio, vindo da
    planilha de fornecedores enviada JUNTO com essa venda (ver
    `api/index.py`). Usado só para estimar despesas/lucro bruto no dashboard
    (ver `_calcular_despesas_e_lucro`) — nunca para decidir nada sobre a
    venda em si. SKU sem fornecedor cadastrado naquele upload fica com custo
    nulo, nunca um valor inventado."""
    df = pedidos_completos.copy()
    if "id_pedido" not in df.columns:
        df["id_pedido"] = pd.NA
    else:
        # Se a coluna tiver QUALQUER linha vazia, o pandas lê id_pedido como
        # float64 (mesmo quando o resto são números inteiros). Tentar
        # atribuir um id sintético (texto) numa coluna float64 quebra com
        # TypeError — e isso derrubava o upsert inteiro em silêncio (mesma
        # classe de bug do NaN em produto/categoria). `object` aceita os dois
        # tipos sem conflito.
        df["id_pedido"] = df["id_pedido"].astype(object)

    sem_id = df["id_pedido"].isna() | (df["id_pedido"].astype(str).str.strip() == "")
    if sem_id.any():
        # Mesma chave de `_gerar_id_pedido_sintetico`, montada em lista (o
        # `apply(axis=1)` levava segundos em 100 mil linhas).
        sub = df.loc[sem_id]
        df.loc[sem_id, "id_pedido"] = [
            "sint_" + hashlib.sha256(f"{d.date()}|{s}|{c}|{q}|{p}".encode()).hexdigest()[:24]
            for d, s, c, q, p in zip(
                sub["data"],
                sub["sku"],
                sub["canal"],
                sub["quantidade"].tolist(),
                sub["preco_unitario"].tolist(),
                strict=True,
            )
        ]

    # Montagem coluna a coluna em vez de `iterrows` (item 11: 17 s em 100 mil
    # linhas de uma loja de 1.000 SKUs; a saída é a mesma, linha por linha).
    custos_por_sku = custos_por_sku or {}
    agora = pd.Timestamp.now(tz="UTC").isoformat()
    n = len(df)

    def _opcional(coluna: str) -> list:
        return [_valor_ou_none(v) for v in df[coluna].tolist()] if coluna in df.columns else [None] * n

    skus = df["sku"].tolist()
    quantidades = [float(q) for q in df["quantidade"].tolist()]
    precos = [float(p) for p in df["preco_unitario"].tolist()]
    custos = [custos_por_sku.get(s) for s in skus]
    registros = []
    for id_pedido, data, canal, sku, produto, categoria, qtd, preco, status, status_norm, custo in zip(
        df["id_pedido"].tolist(),
        df["data"],
        df["canal"].tolist(),
        skus,
        _opcional("produto"),
        _opcional("categoria"),
        quantidades,
        precos,
        _opcional("status_pedido"),
        df["status_normalizado"].tolist(),
        custos,
        strict=True,
    ):
        registros.append(
            {
                "id_pedido": _formatar_id_pedido(id_pedido),
                "data_venda": data.date().isoformat(),
                "canal": canal,
                "sku": sku,
                "produto": produto,
                "categoria": categoria,
                "quantidade": qtd,
                "preco_unitario": preco,
                "preco_total": qtd * preco,
                "status_pedido": status,
                "status_normalizado": status_norm,
                "custo_unitario_estimado": float(custo) if custo is not None else None,
                "custo_total_estimado": float(custo) * qtd if custo is not None else None,
                "atualizado_em": agora,
            }
        )
    return registros


_clientes: dict[tuple[str, str], object] = {}
_trava_clientes = threading.Lock()


def _obter_client():
    """Cliente do Supabase reaproveitado (item 7): antes, cada consulta criava
    um cliente novo (nova conexão HTTP e TLS a cada chamada)."""
    url = os.environ.get("SUPABASE_URL")
    chave = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not chave:
        return None
    with _trava_clientes:
        client = _clientes.get((url, chave))
        if client is None:
            from supabase import create_client  # import tardio: opcional, só quando configurado

            client = _clientes[(url, chave)] = create_client(url, chave)
        return client


def consultar_periodo_no_banco(tenant_id: str, nome_periodo: str, referencia: pd.Timestamp) -> dict:
    """Mesmo resultado de `consultar_periodo`, mas a soma é feita no Postgres
    (função `metricas_periodo`, item 7): não baixa o histórico inteiro."""
    if nome_periodo not in PERIODOS_NOMEADOS:
        raise ValueError(f"Período desconhecido: {nome_periodo!r}. Opções: {sorted(PERIODOS_NOMEADOS)}")
    client = _obter_client()
    if client is None:
        raise HistoricoIndisponivel("Histórico persistente não configurado (SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY).")
    inicio, fim = PERIODOS_NOMEADOS[nome_periodo](referencia)
    resposta = client.rpc(
        "metricas_periodo",
        {"p_tenant": tenant_id, "p_inicio": inicio.date().isoformat(), "p_fim": fim.date().isoformat()},
    ).execute()
    metricas = _normalizar_metricas_sql(resposta.data)
    metricas["periodo"] = nome_periodo
    metricas["inicio"] = inicio.date().isoformat()
    metricas["fim"] = (fim - pd.Timedelta(days=1)).date().isoformat()
    return metricas


def _normalizar_metricas_sql(dados) -> dict:
    """numeric do Postgres chega como número ou texto: tudo vira float/int,
    no mesmo formato de `calcular_metricas_periodo`."""
    if not isinstance(dados, dict) or not dados.get("n_pedidos_total"):
        return _metricas_zeradas()
    saida = dict(dados)
    for campo in (
        "faturamento_total",
        "unidades_total",
        "ticket_medio",
        "taxa_cancelamento_percentual",
        "despesas_total",
        "lucro_bruto_total",
        "margem_bruta_percentual",
    ):
        if saida.get(campo) is not None:
            saida[campo] = float(saida[campo])
    for campo in ("n_pedidos_total", "n_pedidos_validos", "n_pedidos_cancelados_ou_devolvidos"):
        saida[campo] = int(saida[campo])
    for grupo in ("por_canal", "por_categoria", "por_sku"):
        saida[grupo] = {
            k: {"faturamento": float(v["faturamento"]), "unidades": float(v["unidades"]), "pedidos": int(v["pedidos"])}
            for k, v in (saida.get(grupo) or {}).items()
        }
    saida["despesas_estimativa_parcial"] = bool(saida.get("despesas_estimativa_parcial"))
    return saida


def upsert_pedidos(
    pedidos_completos: pd.DataFrame, custos_por_sku: dict[str, float] | None = None, *, tenant_id: str
) -> ResultadoUpsert:
    """Insere pedidos novos e atualiza os já existentes (por id_pedido) na
    tabela `pedidos_historico`, e registra um snapshot da execução em
    `snapshots_importacao`. Nunca apaga ou sobrescreve pedidos de uploads
    anteriores que não estejam na planilha atual.

    `custos_por_sku`: ver `preparar_pedidos_para_upsert` — repassado como
    está, opcional.

    `tenant_id`: empresa dona dos pedidos (ver src/auth.py). O mesmo
    `id_pedido` em duas empresas são dois pedidos diferentes — a chave de
    dedup é (tenant_id, id_pedido, sku)."""
    client = _obter_client()
    if client is None:
        raise HistoricoIndisponivel(
            "Histórico persistente não configurado: defina SUPABASE_URL e "
            "SUPABASE_SERVICE_ROLE_KEY nas variáveis de ambiente para ativar esse "
            "recurso. O resto do sistema (análise, recomendações, chat) funciona "
            "normalmente sem ele."
        )

    registros = preparar_pedidos_para_upsert(pedidos_completos, custos_por_sku)
    for registro in registros:
        registro["tenant_id"] = tenant_id
    if not registros:
        return ResultadoUpsert(linhas_recebidas=0, linhas_novas=0, linhas_atualizadas=0)

    # Chave (tenant_id, id_pedido, sku): um pedido com vários itens é uma
    # linha por SKU. O mesmo (pedido, SKU) repetido no lote fica com a última
    # ocorrência — o Postgres recusa o lote inteiro se a chave se repetir.
    por_chave = {(r["id_pedido"], r["sku"]): r for r in registros}
    registros = list(por_chave.values())
    ids = sorted({id_pedido for id_pedido, _ in por_chave})
    existentes: set[tuple[str, str]] = set()
    tamanho_lote = 500
    for inicio in range(0, len(ids), tamanho_lote):
        lote = ids[inicio : inicio + tamanho_lote]
        resposta = (
            client.table("pedidos_historico")
            .select("id_pedido,sku")
            .eq("tenant_id", tenant_id)
            .in_("id_pedido", lote)
            .execute()
        )
        existentes.update((linha["id_pedido"], linha["sku"]) for linha in resposta.data)

    client.table("pedidos_historico").upsert(registros, on_conflict="tenant_id,id_pedido,sku").execute()

    linhas_novas = len(por_chave.keys() - existentes)
    linhas_atualizadas = len(por_chave.keys() & existentes)

    client.table("snapshots_importacao").insert(
        {
            "tenant_id": tenant_id,
            "linhas_recebidas": len(registros),
            "linhas_novas": linhas_novas,
            "linhas_atualizadas": linhas_atualizadas,
            "linhas_invalidas": 0,
        }
    ).execute()

    return ResultadoUpsert(
        linhas_recebidas=len(registros), linhas_novas=linhas_novas, linhas_atualizadas=linhas_atualizadas
    )


def buscar_historico_completo(tenant_id: str) -> pd.DataFrame:
    """Todos os pedidos já importados pela empresa `tenant_id` (de qualquer
    upload anterior dela, nunca de outra empresa), prontos para
    `consultar_periodo`. Levanta `HistoricoIndisponivel` se o Supabase
    não estiver configurado."""
    client = _obter_client()
    if client is None:
        raise HistoricoIndisponivel(
            "Histórico persistente não configurado: defina SUPABASE_URL e "
            "SUPABASE_SERVICE_ROLE_KEY nas variáveis de ambiente."
        )

    registros: list[dict] = []
    tamanho_pagina = 1000
    inicio = 0
    while True:
        resposta = (
            client.table("pedidos_historico")
            .select("*")
            .eq("tenant_id", tenant_id)
            .range(inicio, inicio + tamanho_pagina - 1)
            .execute()
        )
        pagina = resposta.data
        registros.extend(pagina)
        if len(pagina) < tamanho_pagina:
            break
        inicio += tamanho_pagina

    colunas = [
        "data",
        "sku",
        "canal",
        "categoria",
        "quantidade",
        "preco_unitario",
        "status_normalizado",
        "custo_total_estimado",
    ]
    if not registros:
        return pd.DataFrame(columns=colunas)

    df = pd.DataFrame(registros)
    df["data"] = pd.to_datetime(df["data_venda"])
    df["quantidade"] = df["quantidade"].astype(float)
    df["preco_unitario"] = df["preco_unitario"].astype(float)
    if "custo_total_estimado" in df.columns:
        df["custo_total_estimado"] = df["custo_total_estimado"].astype(float)
    return df


def listar_periodos_disponiveis() -> list[str]:
    return sorted(PERIODOS_NOMEADOS)
