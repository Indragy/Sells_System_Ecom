"""
Testes para src/historico.py: motor de agregação por período (janelas móveis
e períodos de calendário) e a preparação de registros para o histórico
persistente.

Cada teste de métricas recalcula o valor esperado manualmente com pandas puro
(filtro + soma direto no DataFrame de teste, sem chamar calcular_metricas_periodo
duas vezes) e compara com o resultado de consultar_periodo — exatamente a
verificação "antes/depois direto dos dados brutos" pedida na auditoria, agora
para o motor de períodos.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from historico import (  # noqa: E402
    PERIODOS_NOMEADOS,
    calcular_metricas_periodo,
    consultar_periodo,
    filtrar_por_data,
    limites_ano,
    limites_mes,
    limites_semana,
    limites_trimestre,
    preparar_pedidos_para_upsert,
    serie_mensal,
)

REFERENCIA = pd.Timestamp("2026-09-17")


def _pedidos_df() -> pd.DataFrame:
    linhas = [
        # row1: só no ano
        {"data": "2026-01-15", "sku": "SKU_A", "canal": "Mercado Livre", "categoria": "Eletronicos", "quantidade": 5, "preco_unitario": 100.0, "status_normalizado": "entregue"},
        # row2: trimestre (Q3) e ano
        {"data": "2026-07-05", "sku": "SKU_A", "canal": "Shopee", "categoria": "Eletronicos", "quantidade": 3, "preco_unitario": 50.0, "status_normalizado": "entregue"},
        # row3: trimestre e ano, CANCELADO (não conta em faturamento, conta em cancelamento)
        {"data": "2026-08-20", "sku": "SKU_B", "canal": "Mercado Livre", "categoria": "Casa", "quantidade": 2, "preco_unitario": 200.0, "status_normalizado": "cancelado"},
        # row4: mês, trimestre, últimos 30 dias e ano
        {"data": "2026-09-01", "sku": "SKU_A", "canal": "Mercado Livre", "categoria": "Eletronicos", "quantidade": 10, "preco_unitario": 20.0, "status_normalizado": "entregue"},
        # row5: mês, trimestre, últimos 30 dias e ano, DEVOLVIDO
        {"data": "2026-09-10", "sku": "SKU_B", "canal": "Shopee", "categoria": "Casa", "quantidade": 4, "preco_unitario": 30.0, "status_normalizado": "devolvido"},
        # row6: mês, trimestre, últimos 30 dias e ano
        {"data": "2026-09-15", "sku": "SKU_A", "canal": "Mercado Livre", "categoria": "Eletronicos", "quantidade": 1, "preco_unitario": 20.0, "status_normalizado": "entregue"},
        # row7: no dia da referência -> conta em mês/trimestre/ano, mas fora de "últimos 30 dias" ([início, fim) exclui o próprio dia de referência)
        {"data": "2026-09-17", "sku": "SKU_C", "canal": "Shopee", "categoria": "Brinquedos", "quantidade": 6, "preco_unitario": 15.0, "status_normalizado": "em_transito"},
        # row8: mês anterior (agosto), mas ainda no trimestre e no ano, e dentro de "últimos 30 dias"
        {"data": "2026-08-25", "sku": "SKU_D", "canal": "Mercado Livre", "categoria": "Eletronicos", "quantidade": 2, "preco_unitario": 40.0, "status_normalizado": "entregue"},
    ]
    df = pd.DataFrame(linhas)
    df["data"] = pd.to_datetime(df["data"])
    return df


# ---------------------------------------------------------------------------
# Limites de calendário
# ---------------------------------------------------------------------------
def test_limites_mes_trimestre_ano_batem_com_calendario():
    assert limites_mes(REFERENCIA) == (pd.Timestamp("2026-09-01"), pd.Timestamp("2026-10-01"))
    assert limites_trimestre(REFERENCIA) == (pd.Timestamp("2026-07-01"), pd.Timestamp("2026-10-01"))
    assert limites_ano(REFERENCIA) == (pd.Timestamp("2026-01-01"), pd.Timestamp("2027-01-01"))


def test_semana_atual_comeca_na_segunda_e_dura_7_dias_e_contem_a_referencia():
    inicio, fim = limites_semana(REFERENCIA)
    assert inicio.weekday() == 0  # segunda-feira
    assert (fim - inicio) == pd.Timedelta(days=7)
    assert inicio <= REFERENCIA < fim


def test_periodos_anteriores_apontam_exatamente_para_o_periodo_anterior():
    # Referência está no 3º trimestre (jul-set) de 2026 -> mês anterior é
    # agosto, trimestre anterior é abr-jun, ano anterior é 2025.
    assert PERIODOS_NOMEADOS["mes_anterior"](REFERENCIA) == (pd.Timestamp("2026-08-01"), pd.Timestamp("2026-09-01"))
    assert PERIODOS_NOMEADOS["trimestre_anterior"](REFERENCIA) == (
        pd.Timestamp("2026-04-01"),
        pd.Timestamp("2026-07-01"),
    )
    assert PERIODOS_NOMEADOS["ano_anterior"](REFERENCIA) == (pd.Timestamp("2025-01-01"), pd.Timestamp("2026-01-01"))


# ---------------------------------------------------------------------------
# Métricas: cada teste recalcula manualmente com pandas e compara exatamente
# ---------------------------------------------------------------------------
def test_metricas_mes_atual_batem_com_recalculo_manual():
    pedidos = _pedidos_df()
    resultado = consultar_periodo(pedidos, "mes_atual", REFERENCIA)

    # Recalculado manualmente, direto do DataFrame bruto, sem usar
    # calcular_metricas_periodo: linhas de setembro/2026 são row4, row5, row6, row7.
    do_mes = pedidos[(pedidos["data"] >= "2026-09-01") & (pedidos["data"] < "2026-10-01")]
    assert len(do_mes) == 4
    validos_manual = do_mes[do_mes["status_normalizado"].isin({"entregue", "em_transito", "sem_status"})]
    faturamento_manual = float((validos_manual["quantidade"] * validos_manual["preco_unitario"]).sum())

    assert resultado["periodo"] == "mes_atual"
    assert resultado["n_pedidos_total"] == 4
    assert resultado["n_pedidos_validos"] == 3
    assert resultado["n_pedidos_cancelados_ou_devolvidos"] == 1
    assert resultado["taxa_cancelamento_percentual"] == pytest.approx(25.0)
    assert resultado["faturamento_total"] == pytest.approx(faturamento_manual)
    assert resultado["faturamento_total"] == pytest.approx(310.0)  # 10*20 + 1*20 + 6*15
    assert resultado["unidades_total"] == pytest.approx(17.0)
    assert resultado["ticket_medio"] == pytest.approx(310.0 / 3)
    assert resultado["por_canal"]["Mercado Livre"] == {"faturamento": pytest.approx(220.0), "unidades": pytest.approx(11.0), "pedidos": 2}
    assert resultado["por_canal"]["Shopee"] == {"faturamento": pytest.approx(90.0), "unidades": pytest.approx(6.0), "pedidos": 1}
    assert resultado["por_sku"]["SKU_A"]["pedidos"] == 2
    assert resultado["por_sku"]["SKU_C"]["faturamento"] == pytest.approx(90.0)
    assert resultado["por_categoria"]["Eletronicos"]["faturamento"] == pytest.approx(220.0)


def test_metricas_trimestre_atual_batem_com_recalculo_manual():
    pedidos = _pedidos_df()
    resultado = consultar_periodo(pedidos, "trimestre_atual", REFERENCIA)

    do_trimestre = pedidos[(pedidos["data"] >= "2026-07-01") & (pedidos["data"] < "2026-10-01")]
    assert len(do_trimestre) == 7  # row2, row3, row4, row5, row6, row7, row8 (jul a set)
    validos_manual = do_trimestre[do_trimestre["status_normalizado"].isin({"entregue", "em_transito", "sem_status"})]
    faturamento_manual = float((validos_manual["quantidade"] * validos_manual["preco_unitario"]).sum())

    assert resultado["faturamento_total"] == pytest.approx(faturamento_manual)
    assert resultado["faturamento_total"] == pytest.approx(540.0)  # 150+200+20+90+80
    assert resultado["unidades_total"] == pytest.approx(22.0)
    assert resultado["n_pedidos_total"] == 7
    assert resultado["n_pedidos_cancelados_ou_devolvidos"] == 2
    assert resultado["taxa_cancelamento_percentual"] == pytest.approx((2 / 7) * 100)
    assert resultado["ticket_medio"] == pytest.approx(540.0 / 5)


def test_metricas_ano_atual_batem_com_recalculo_manual():
    pedidos = _pedidos_df()
    resultado = consultar_periodo(pedidos, "ano_atual", REFERENCIA)

    do_ano = pedidos[(pedidos["data"] >= "2026-01-01") & (pedidos["data"] < "2027-01-01")]
    assert len(do_ano) == 8  # todas as linhas de teste são de 2026
    validos_manual = do_ano[do_ano["status_normalizado"].isin({"entregue", "em_transito", "sem_status"})]
    faturamento_manual = float((validos_manual["quantidade"] * validos_manual["preco_unitario"]).sum())

    assert resultado["faturamento_total"] == pytest.approx(faturamento_manual)
    assert resultado["faturamento_total"] == pytest.approx(1040.0)
    assert resultado["unidades_total"] == pytest.approx(27.0)
    assert resultado["n_pedidos_total"] == 8
    assert resultado["n_pedidos_validos"] == 6
    assert resultado["taxa_cancelamento_percentual"] == pytest.approx(25.0)


def test_metricas_ultimos_30_dias_batem_com_recalculo_manual_e_exclui_o_proprio_dia_de_referencia():
    pedidos = _pedidos_df()
    resultado = consultar_periodo(pedidos, "ultimos_30_dias", REFERENCIA)

    inicio_esperado = REFERENCIA - pd.Timedelta(days=30)
    do_periodo = pedidos[(pedidos["data"] >= inicio_esperado) & (pedidos["data"] < REFERENCIA)]
    assert len(do_periodo) == 5  # row3, row4, row5, row6, row8 (row7 é no próprio dia de referência, excluído)
    assert "2026-09-17" not in do_periodo["data"].astype(str).values

    validos_manual = do_periodo[do_periodo["status_normalizado"].isin({"entregue", "em_transito", "sem_status"})]
    faturamento_manual = float((validos_manual["quantidade"] * validos_manual["preco_unitario"]).sum())

    assert resultado["faturamento_total"] == pytest.approx(faturamento_manual)
    assert resultado["faturamento_total"] == pytest.approx(300.0)  # row4(200) + row6(20) + row8(80)
    assert resultado["n_pedidos_total"] == 5
    assert resultado["n_pedidos_validos"] == 3
    assert resultado["taxa_cancelamento_percentual"] == pytest.approx(40.0)


def test_periodo_sem_nenhum_pedido_fica_zerado_sem_dividir_por_zero():
    pedidos = _pedidos_df()
    resultado = consultar_periodo(pedidos, "ultimos_7_dias", pd.Timestamp("2020-01-01"))

    assert resultado["n_pedidos_total"] == 0
    assert resultado["faturamento_total"] == 0.0
    assert resultado["ticket_medio"] is None
    assert resultado["taxa_cancelamento_percentual"] is None


def test_consultar_periodo_com_nome_invalido_levanta_erro():
    with pytest.raises(ValueError):
        consultar_periodo(_pedidos_df(), "periodo_que_nao_existe", REFERENCIA)


# ---------------------------------------------------------------------------
# Preparação de registros para upsert (dedup por id_pedido)
# ---------------------------------------------------------------------------
def test_preparar_pedidos_usa_id_pedido_da_planilha_quando_presente():
    df = pd.DataFrame(
        [
            {
                "id_pedido": "PED-123",
                "data": pd.Timestamp("2026-09-01"),
                "sku": "SKU_A",
                "canal": "Mercado Livre",
                "quantidade": 2,
                "preco_unitario": 10.0,
                "status_normalizado": "entregue",
            }
        ]
    )
    registros = preparar_pedidos_para_upsert(df)
    assert registros[0]["id_pedido"] == "PED-123"
    assert registros[0]["preco_total"] == pytest.approx(20.0)


def test_preparar_pedidos_id_numerico_nao_fica_dependente_do_dtype_da_coluna():
    # Bug real: o pandas lê id_pedido como float64 (não int64) assim que
    # QUALQUER linha da coluna está vazia — o mesmo pedido real (id 123)
    # virava "123" num upload e "123.0" no próximo, quebrando a dedup.
    linha_base = {
        "data": pd.Timestamp("2026-09-01"), "sku": "SKU_A", "canal": "Mercado Livre",
        "quantidade": 2, "preco_unitario": 10.0, "status_normalizado": "entregue",
    }
    # Coluna toda numérica, sem nenhuma linha vazia -> pandas mantém int64.
    df_sem_vazio = pd.DataFrame([{"id_pedido": 123, **linha_base}])
    # Mesma linha, mas a coluna também tem uma linha com id vazio em outro
    # pedido -> pandas promove a coluna inteira para float64 (123 -> 123.0).
    df_com_vazio = pd.DataFrame(
        [{"id_pedido": 123, **linha_base}, {"id_pedido": None, **linha_base}]
    )
    assert df_com_vazio["id_pedido"].dtype == "float64"  # confirma a premissa do bug

    id_sem_vazio = preparar_pedidos_para_upsert(df_sem_vazio)[0]["id_pedido"]
    id_com_vazio = preparar_pedidos_para_upsert(df_com_vazio)[0]["id_pedido"]
    assert id_sem_vazio == id_com_vazio == "123"


def test_preparar_pedidos_gera_id_sintetico_estavel_quando_ausente():
    linha = {
        "data": pd.Timestamp("2026-09-01"),
        "sku": "SKU_A",
        "canal": "Mercado Livre",
        "quantidade": 2,
        "preco_unitario": 10.0,
        "status_normalizado": "entregue",
    }
    df = pd.DataFrame([linha, linha])  # mesma linha duas vezes (ex.: reimportação do mesmo arquivo)

    registros = preparar_pedidos_para_upsert(df)

    assert registros[0]["id_pedido"] == registros[1]["id_pedido"]  # estável -> mesma venda gera o mesmo id
    assert registros[0]["id_pedido"].startswith("sint_")


def test_preparar_pedidos_calcula_custo_estimado_quando_sku_tem_fornecedor():
    df = pd.DataFrame(
        [
            {"data": pd.Timestamp("2026-09-01"), "sku": "SKU_A", "canal": "Mercado Livre",
             "quantidade": 3, "preco_unitario": 10.0, "status_normalizado": "entregue"},
            {"data": pd.Timestamp("2026-09-02"), "sku": "SKU_SEM_FORNECEDOR", "canal": "Shopee",
             "quantidade": 2, "preco_unitario": 5.0, "status_normalizado": "entregue"},
        ]
    )
    registros = preparar_pedidos_para_upsert(df, custos_por_sku={"SKU_A": 4.0})

    sku_a = next(r for r in registros if r["sku"] == "SKU_A")
    assert sku_a["custo_unitario_estimado"] == pytest.approx(4.0)
    assert sku_a["custo_total_estimado"] == pytest.approx(12.0)  # 3 * 4.0

    sem_fornecedor = next(r for r in registros if r["sku"] == "SKU_SEM_FORNECEDOR")
    assert sem_fornecedor["custo_unitario_estimado"] is None
    assert sem_fornecedor["custo_total_estimado"] is None


def test_preparar_pedidos_sem_custos_por_sku_fica_tudo_none():
    df = pd.DataFrame(
        [{"data": pd.Timestamp("2026-09-01"), "sku": "SKU_A", "canal": "Mercado Livre",
          "quantidade": 3, "preco_unitario": 10.0, "status_normalizado": "entregue"}]
    )
    registros = preparar_pedidos_para_upsert(df)  # sem o parâmetro, comportamento anterior preservado
    assert registros[0]["custo_unitario_estimado"] is None
    assert registros[0]["custo_total_estimado"] is None


def test_preparar_pedidos_celula_vazia_em_coluna_opcional_vira_none_nao_nan():
    # produto/categoria/status_pedido não são colunas obrigatórias de vendas.csv
    # (ver VENDAS_COLUNAS em ingest.py) — uma célula em branco nelas vira NaN no
    # pandas. NaN não é JSON válido; sem essa conversão, o upsert inteiro falhava
    # em silêncio ao tentar enviar pro Supabase (ver _valor_ou_none).
    df = pd.DataFrame(
        [
            {
                "data": pd.Timestamp("2026-09-01"), "sku": "SKU_A", "canal": "Mercado Livre",
                "quantidade": 1, "preco_unitario": 10.0, "status_normalizado": "entregue",
                "produto": float("nan"), "categoria": float("nan"), "status_pedido": float("nan"),
            }
        ]
    )
    registros = preparar_pedidos_para_upsert(df)
    assert registros[0]["produto"] is None
    assert registros[0]["categoria"] is None
    assert registros[0]["status_pedido"] is None
    for valor in registros[0].values():
        assert not (isinstance(valor, float) and valor != valor)  # nenhum NaN sobra no registro


# ---------------------------------------------------------------------------
# Despesas / lucro bruto estimados (custo do fornecedor × quantidade vendida)
# ---------------------------------------------------------------------------


def test_metricas_sem_coluna_de_custo_despesas_e_lucro_ficam_none():
    # Pedidos "antigos", importados antes de existir a coluna de custo —
    # comportamento anterior preservado, nunca inventa despesa.
    pedidos = _pedidos_df()
    metricas = calcular_metricas_periodo(pedidos)
    assert metricas["despesas_total"] is None
    assert metricas["lucro_bruto_total"] is None
    assert metricas["margem_bruta_percentual"] is None
    assert metricas["despesas_estimativa_parcial"] is False


def test_metricas_com_custo_conhecido_em_todos_os_pedidos():
    pedidos = _pedidos_df()
    pedidos["custo_total_estimado"] = pedidos["quantidade"] * pedidos["preco_unitario"] * 0.4  # custo = 40% do preço

    metricas = calcular_metricas_periodo(pedidos)

    # mesmo faturamento já validado em test_metricas_mes_atual... mas aqui é o período inteiro do fixture
    faturamento_validos = (
        pedidos.loc[pedidos["status_normalizado"].isin({"entregue", "em_transito", "sem_status"})]
    )
    faturamento_esperado = float((faturamento_validos["quantidade"] * faturamento_validos["preco_unitario"]).sum())
    despesas_esperadas = faturamento_esperado * 0.4
    lucro_esperado = faturamento_esperado - despesas_esperadas

    assert metricas["despesas_total"] == pytest.approx(despesas_esperadas)
    assert metricas["lucro_bruto_total"] == pytest.approx(lucro_esperado)
    assert metricas["margem_bruta_percentual"] == pytest.approx(60.0)  # 1 - 0.4
    assert metricas["despesas_estimativa_parcial"] is False


def test_metricas_com_custo_conhecido_so_em_parte_dos_pedidos():
    pedidos = _pedidos_df()
    pedidos["custo_total_estimado"] = float("nan")
    # só dá custo conhecido pro SKU_A (linhas 0, 1, 3, 5) — deixa o resto sem custo
    mascara_sku_a = pedidos["sku"] == "SKU_A"
    pedidos.loc[mascara_sku_a, "custo_total_estimado"] = (
        pedidos.loc[mascara_sku_a, "quantidade"] * pedidos.loc[mascara_sku_a, "preco_unitario"] * 0.5
    )

    metricas = calcular_metricas_periodo(pedidos)

    assert metricas["despesas_estimativa_parcial"] is True
    assert metricas["despesas_total"] is not None
    # despesas/lucro calculados só sobre o subconjunto SKU_A válido (entregue), não sobre tudo
    validos_sku_a = pedidos.loc[
        mascara_sku_a & pedidos["status_normalizado"].isin({"entregue", "em_transito", "sem_status"})
    ]
    faturamento_subset = float((validos_sku_a["quantidade"] * validos_sku_a["preco_unitario"]).sum())
    despesas_esperadas = faturamento_subset * 0.5
    assert metricas["despesas_total"] == pytest.approx(despesas_esperadas)
    assert metricas["lucro_bruto_total"] == pytest.approx(faturamento_subset - despesas_esperadas)


def test_metricas_sem_nenhum_pedido_valido_com_custo_mesmo_com_coluna_presente():
    pedidos = _pedidos_df()
    pedidos["custo_total_estimado"] = pd.NA  # coluna existe, mas nenhum valor preenchido
    metricas = calcular_metricas_periodo(pedidos)
    assert metricas["despesas_total"] is None
    assert metricas["lucro_bruto_total"] is None
    assert metricas["despesas_estimativa_parcial"] is False


# ---------------------------------------------------------------------------
# serie_mensal (série temporal para o gráfico de tendência do dashboard)
# ---------------------------------------------------------------------------
def test_serie_mensal_devolve_exatamente_n_meses_terminando_no_mes_de_referencia():
    pedidos = _pedidos_df()
    serie = serie_mensal(pedidos, meses=12, referencia=REFERENCIA)

    assert len(serie) == 12
    assert serie[-1]["mes"] == "2026-09"  # mês da referência é sempre o último ponto
    assert serie[0]["mes"] == "2025-10"  # 12 meses antes, o mais antigo
    assert [p["mes"] for p in serie] == sorted(p["mes"] for p in serie)  # ordem cronológica


def test_serie_mensal_mes_sem_nenhum_pedido_aparece_zerado_nao_e_omitido():
    # Regressão: um gráfico de tendência com meses "faltando" (em vez de
    # zerados) quebraria o eixo do tempo — o mês tem que aparecer com 0, não
    # sumir da série.
    pedidos = _pedidos_df()
    serie = serie_mensal(pedidos, meses=12, referencia=REFERENCIA)

    dezembro_2025 = next(p for p in serie if p["mes"] == "2025-12")
    assert dezembro_2025["n_pedidos_total"] == 0
    assert dezembro_2025["faturamento_total"] == 0.0
    assert dezembro_2025["ticket_medio"] is None


def test_serie_mensal_mes_de_referencia_bate_com_recalculo_manual():
    pedidos = _pedidos_df()
    serie = serie_mensal(pedidos, meses=1, referencia=REFERENCIA)  # só o mês da própria referência

    assert len(serie) == 1
    setembro = serie[0]
    assert setembro["mes"] == "2026-09"
    # mesmo valor já verificado em test_metricas_mes_atual_batem_com_recalculo_manual
    assert setembro["faturamento_total"] == pytest.approx(310.0)
    assert setembro["n_pedidos_total"] == 4


# ---------------------------------------------------------------------------
# Filtro por data (dashboard)
# ---------------------------------------------------------------------------


def test_filtrar_por_data_sem_limites_devolve_tudo():
    pedidos = _pedidos_df()
    resultado = filtrar_por_data(pedidos, desde=None, ate=None)
    assert len(resultado) == len(pedidos)


def test_filtrar_por_data_so_desde():
    pedidos = _pedidos_df()
    resultado = filtrar_por_data(pedidos, desde=pd.Timestamp("2026-09-01"), ate=None)
    # linhas de 01/09, 10/09, 15/09, 17/09 -> 4 pedidos
    assert len(resultado) == 4
    assert (resultado["data"] >= pd.Timestamp("2026-09-01")).all()


def test_filtrar_por_data_so_ate():
    pedidos = _pedidos_df()
    resultado = filtrar_por_data(pedidos, desde=None, ate=pd.Timestamp("2026-07-31"))
    # linhas de 15/01 e 05/07 -> 2 pedidos
    assert len(resultado) == 2


def test_filtrar_por_data_intervalo_fechado_inclui_o_ultimo_dia_inteiro():
    pedidos = _pedidos_df()
    # "ate" é uma data (meia-noite): precisa incluir os pedidos daquele
    # próprio dia, não só até 00:00 dele.
    resultado = filtrar_por_data(
        pedidos, desde=pd.Timestamp("2026-09-15"), ate=pd.Timestamp("2026-09-15")
    )
    assert len(resultado) == 1
    assert resultado.iloc[0]["sku"] == "SKU_A"


def test_filtrar_por_data_usado_com_calcular_metricas_periodo():
    pedidos = _pedidos_df()
    filtrados = filtrar_por_data(pedidos, desde=pd.Timestamp("2026-09-01"), ate=pd.Timestamp("2026-09-30"))
    metricas = calcular_metricas_periodo(filtrados)
    # mesmo resultado já verificado em test_metricas_mes_atual_batem_com_recalculo_manual
    assert metricas["faturamento_total"] == pytest.approx(310.0)
    assert metricas["n_pedidos_total"] == 4


# ---------------------------------------------------------------------------
# Isolamento entre empresas no histórico persistente
# ---------------------------------------------------------------------------


class _ConsultaFalsa:
    def __init__(self, banco: dict, nome: str):
        self._banco, self._nome, self._filtros, self._modo = banco, nome, [], "select"

    def select(self, *_a, **_k):
        return self

    def eq(self, campo, valor):
        self._filtros.append(lambda l, c=campo, v=valor: l.get(c) == v)
        return self

    def in_(self, campo, valores):
        self._filtros.append(lambda l, c=campo, v=set(valores): l.get(c) in v)
        return self

    def range(self, inicio, fim):
        self._range = (inicio, fim)
        return self

    def upsert(self, registros, on_conflict):
        self._modo, self._registros, self._chave = "upsert", registros, on_conflict.split(",")
        return self

    def insert(self, registro):
        self._modo, self._registros = "insert", [registro]
        return self

    def execute(self):
        linhas = self._banco.setdefault(self._nome, [])
        if self._modo == "upsert":
            # Igual ao Postgres: o mesmo lote não pode ter duas linhas com a mesma chave
            # ("ON CONFLICT DO UPDATE command cannot affect row a second time").
            chaves = [tuple(r[c] for c in self._chave) for r in self._registros]
            if len(chaves) != len(set(chaves)):
                raise RuntimeError("ON CONFLICT DO UPDATE command cannot affect row a second time")
            for registro in self._registros:
                chave = tuple(registro[c] for c in self._chave)
                linhas[:] = [l for l in linhas if tuple(l.get(c) for c in self._chave) != chave] + [registro]
            return type("R", (), {"data": []})()
        if self._modo == "insert":
            linhas.extend(self._registros)
            return type("R", (), {"data": []})()
        dados = [l for l in linhas if all(f(l) for f in self._filtros)]
        if hasattr(self, "_range"):
            dados = dados[self._range[0] : self._range[1] + 1]
        return type("R", (), {"data": dados})()


class _BancoFalso:
    def __init__(self):
        self.tabelas: dict = {}

    def table(self, nome):
        return _ConsultaFalsa(self.tabelas, nome)


def test_mesmo_id_de_pedido_em_duas_empresas_sao_pedidos_diferentes_e_nunca_se_misturam(monkeypatch):
    import historico

    banco = _BancoFalso()
    monkeypatch.setattr(historico, "_obter_client", lambda: banco)
    pedidos = pd.DataFrame(
        {
            "id_pedido": ["P1"],
            "data": pd.to_datetime(["2026-09-01"]),
            "sku": ["SKU001"],
            "canal": ["Shopee"],
            "quantidade": [2],
            "preco_unitario": [10.0],
            "status_normalizado": ["entregue"],
        }
    )

    historico.upsert_pedidos(pedidos, tenant_id="empresa-a")
    historico.upsert_pedidos(pedidos.assign(quantidade=[7]), tenant_id="empresa-b")

    assert len(banco.tabelas["pedidos_historico"]) == 2  # nenhum sobrescreveu o outro
    da_a = historico.buscar_historico_completo("empresa-a")
    da_b = historico.buscar_historico_completo("empresa-b")
    assert da_a["quantidade"].tolist() == [2.0]
    assert da_b["quantidade"].tolist() == [7.0]
    assert {s["tenant_id"] for s in banco.tabelas["snapshots_importacao"]} == {"empresa-a", "empresa-b"}


def test_pedido_com_3_skus_grava_3_linhas_e_reenvio_nao_duplica(monkeypatch):
    """Item 0: a chave é (tenant_id, id_pedido, sku). Com a chave antiga
    (tenant_id, id_pedido) um pedido com vários itens perdia linhas (ou o
    lote inteiro falhava no Postgres)."""
    import historico

    banco = _BancoFalso()
    monkeypatch.setattr(historico, "_obter_client", lambda: banco)
    pedido = pd.DataFrame(
        {
            "id_pedido": ["P9", "P9", "P9"],
            "data": pd.to_datetime(["2026-09-01"] * 3),
            "sku": ["SKU_A", "SKU_B", "SKU_C"],
            "canal": ["Shopee"] * 3,
            "quantidade": [1, 2, 3],
            "preco_unitario": [10.0, 20.0, 30.0],
            "status_normalizado": ["entregue"] * 3,
        }
    )

    primeiro = historico.upsert_pedidos(pedido, tenant_id="empresa-a")
    assert len(banco.tabelas["pedidos_historico"]) == 3
    assert (primeiro.linhas_novas, primeiro.linhas_atualizadas) == (3, 0)

    segundo = historico.upsert_pedidos(pedido.assign(quantidade=[5, 2, 3]), tenant_id="empresa-a")
    assert len(banco.tabelas["pedidos_historico"]) == 3  # reenvio atualiza, não duplica
    assert (segundo.linhas_novas, segundo.linhas_atualizadas) == (0, 3)
    lido = historico.buscar_historico_completo("empresa-a").sort_values("sku")
    assert lido["quantidade"].tolist() == [5.0, 2.0, 3.0]
