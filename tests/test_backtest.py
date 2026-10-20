"""
Testes para src/backtest.py.

O cenário de ruptura evitada é verificado à mão (números pequenos e
redondos, ver comentários passo a passo) para garantir que a reconstrução
retroativa e a simulação "com Alfred" fazem exatamente a conta que a
docstring do módulo descreve — não só "roda sem erro".
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from backtest import (  # noqa: E402
    PREMISSAS_BACKTEST,
    PREMISSAS_BACKTEST_COMPARATIVO,
    _calcular_velocidades_rolling_origin,
    _capital_excesso_evitavel_reais,
    _checkpoints_rolling_origin,
    _simular_ruptura_sku,
    executar_backtest,
    executar_backtest_comparativo,
)


def _vendas_constantes(sku: str, inicio: str, n_dias: int, quantidade: float, preco_unitario: float) -> pd.DataFrame:
    datas = pd.date_range(inicio, periods=n_dias, freq="D")
    return pd.DataFrame(
        {
            "data": datas,
            "sku": sku,
            "canal": "Mercado Livre",
            "quantidade": quantidade,
            "preco_unitario": preco_unitario,
        }
    )


def _estoque_df(linhas: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(linhas)


def _fornecedores_df(linhas: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(linhas)


# ---------------------------------------------------------------------------
# Cenário hand-verificado: ruptura evitada
#
# 40 dias de venda constante (10 unid./dia) antes de "hoje" -> velocidade de
# referência = 10,0 exatamente (as 3 janelas de 7/14/30 dias batem com os
# dados). Estoque atual = 0 -> reconstrução retroativa mostra exatamente 1
# dia de ruptura (o último dia da janela de backtest de 5 dias, que é
# justamente "estoque_atual" = 0). lead_time = 2 dias, MOQ = 1.
#
# Reconstrução retroativa (estoque(dia) = 0 + soma(vendas futuras no período)):
#   10-10 (último dia): 0            -> RUPTURA
#   10-09:              10
#   10-08:              20
#   10-07:              30
#   10-06 (1º dia):     40
#
# Simulação "com Alfred" (ponto_pedido = 10*2+0 = 20):
#   10-06: 40 -10 = 30            (30 > ponto_pedido, sem pedido)
#   10-07: 30 -10 = 20            (20 <= ponto_pedido -> pedido de 280un, chega 10-09)
#   10-08: 20 -10 = 10            (pedido já pendente, não dispara outro)
#   10-09: chega o pedido (+280) = 290, depois -10 = 280
#   10-10: 280 -10 = 270          (nunca chega a <= 0)
#
# -> 0 dias de ruptura simulados, 1 dia evitado.
# -> R$ evitado = 1 dia * velocidade média (10,0) * margem (preço 50 - custo 30 = 20) = 200,0
# ---------------------------------------------------------------------------
def test_backtest_ruptura_evitada_bate_com_a_conta_manual():
    hoje = pd.Timestamp("2026-10-11")
    vendas = _vendas_constantes("SKU_X", "2026-09-01", n_dias=40, quantidade=10.0, preco_unitario=50.0)
    estoque = _estoque_df(
        [{"sku": "SKU_X", "produto": "Produto X", "estoque_atual": 0, "estoque_minimo": 0, "deposito": "Central"}]
    )
    fornecedores = _fornecedores_df(
        [
            {
                "sku": "SKU_X",
                "fornecedor": "Fornecedor Único",
                "lead_time_dias": 2,
                "lead_time_maximo_dias": 2,
                "quantidade_minima_pedido": 1,
                "custo_unitario": 30.0,
                "ativo": True,
            }
        ]
    )

    resultado = executar_backtest(vendas, estoque, fornecedores, hoje=hoje, janela_dias=5)

    linha = resultado.por_sku.iloc[0]
    assert linha["dias_ruptura_real"] == 1
    assert linha["dias_ruptura_simulado"] == 0
    assert linha["dias_ruptura_evitados"] == 1
    assert linha["r_evitado_ruptura_reais"] == pytest.approx(200.0)

    assert resultado.dias_ruptura_evitados_total == 1
    assert resultado.r_evitado_ruptura_reais == pytest.approx(200.0)
    assert resultado.janela_dias == 5
    assert resultado.premissas == PREMISSAS_BACKTEST


def test_backtest_sem_nenhuma_ruptura_real_nao_mostra_r_evitado():
    # estoque atual bem acima da demanda -> nunca ruptura, mesmo sem Alfred.
    hoje = pd.Timestamp("2026-10-11")
    vendas = _vendas_constantes("SKU_Y", "2026-09-01", n_dias=40, quantidade=2.0, preco_unitario=50.0)
    estoque = _estoque_df(
        [{"sku": "SKU_Y", "produto": "Produto Y", "estoque_atual": 500, "estoque_minimo": 0, "deposito": "Central"}]
    )
    fornecedores = _fornecedores_df(
        [
            {
                "sku": "SKU_Y", "fornecedor": "F1", "lead_time_dias": 5, "lead_time_maximo_dias": 5,
                "quantidade_minima_pedido": 1, "custo_unitario": 10.0, "ativo": True,
            }
        ]
    )

    resultado = executar_backtest(vendas, estoque, fornecedores, hoje=hoje, janela_dias=10)

    linha = resultado.por_sku.iloc[0]
    assert linha["dias_ruptura_real"] == 0
    assert linha["dias_ruptura_evitados"] == 0
    assert linha["r_evitado_ruptura_reais"] == 0.0


# ---------------------------------------------------------------------------
# Capital em excesso evitável (conta estática, não simulada — ver docstring
# do módulo para o porquê)
# ---------------------------------------------------------------------------
def test_capital_excesso_evitavel_so_se_aplica_a_skus_em_excesso():
    valor = _capital_excesso_evitavel_reais(
        urgencia="OK", estoque_atual=1000.0, velocidade_referencia=5.0, estoque_minimo=20.0, custo_unitario=10.0
    )
    assert valor == 0.0


def test_capital_excesso_evitavel_e_a_diferenca_para_o_nivel_saudavel():
    # nível saudável = 5*30 (horizonte padrão) + 20 = 170; excesso = (1000-170)*10 = 8300
    valor = _capital_excesso_evitavel_reais(
        urgencia="Excesso", estoque_atual=1000.0, velocidade_referencia=5.0, estoque_minimo=20.0, custo_unitario=10.0
    )
    assert valor == pytest.approx(8300.0)


def test_capital_excesso_evitavel_nunca_fica_negativo():
    # estoque atual já abaixo do nível saudável -> 0, não negativo.
    valor = _capital_excesso_evitavel_reais(
        urgencia="Excesso", estoque_atual=50.0, velocidade_referencia=5.0, estoque_minimo=20.0, custo_unitario=10.0
    )
    assert valor == 0.0


def test_backtest_sku_em_excesso_aparece_com_capital_evitavel_no_resultado():
    # sem nenhuma venda recente e com muito estoque -> classificado "Excesso"
    # (ver analysis.classificar_urgencia).
    hoje = pd.Timestamp("2026-10-11")
    vendas = pd.DataFrame(columns=["data", "sku", "canal", "quantidade", "preco_unitario"]).astype(
        {"data": "datetime64[ns]", "quantidade": "int64", "preco_unitario": "float64"}
    )
    estoque = _estoque_df(
        [{"sku": "SKU_PARADO", "produto": "Parado", "estoque_atual": 300, "estoque_minimo": 0, "deposito": "Central"}]
    )
    fornecedores = _fornecedores_df(
        [
            {
                "sku": "SKU_PARADO", "fornecedor": "F1", "lead_time_dias": 10, "lead_time_maximo_dias": 10,
                "quantidade_minima_pedido": 1, "custo_unitario": 7.0, "ativo": True,
            }
        ]
    )

    resultado = executar_backtest(vendas, estoque, fornecedores, hoje=hoje, janela_dias=30)

    linha = resultado.por_sku.iloc[0]
    assert linha["urgencia"] == "Excesso"
    # nível saudável = 0*30 + 0 = 0 (sem venda nenhuma) -> todo o estoque é excesso
    assert linha["r_evitado_excesso_reais"] == pytest.approx(300 * 7.0)
    assert resultado.r_evitado_excesso_reais == pytest.approx(300 * 7.0)


def test_backtest_sem_nenhum_sku_devolve_totais_zerados():
    hoje = pd.Timestamp("2026-10-11")
    vendas = pd.DataFrame(columns=["data", "sku", "canal", "quantidade", "preco_unitario"]).astype(
        {"data": "datetime64[ns]", "quantidade": "int64", "preco_unitario": "float64"}
    )
    estoque = _estoque_df([]).reindex(columns=["sku", "produto", "estoque_atual", "estoque_minimo", "deposito"])
    fornecedores = _fornecedores_df([]).reindex(
        columns=["sku", "fornecedor", "lead_time_dias", "lead_time_maximo_dias", "quantidade_minima_pedido", "custo_unitario", "ativo"]
    )

    resultado = executar_backtest(vendas, estoque, fornecedores, hoje=hoje)

    assert resultado.por_sku.empty
    assert resultado.r_evitado_ruptura_reais == 0.0
    assert resultado.r_evitado_excesso_reais == 0.0
    assert resultado.dias_ruptura_evitados_total == 0


# ---------------------------------------------------------------------------
# `_simular_ruptura_sku` generalizada para aceitar uma série de velocidade
# (Parte 2) — o caso escalar (Fase 1) precisa continuar dando exatamente o
# mesmo resultado.
# ---------------------------------------------------------------------------
def test_simular_ruptura_sku_serie_constante_bate_com_escalar():
    dias = pd.date_range("2026-01-01", periods=30, freq="D")
    vendas_diarias = pd.Series([10.0] * 30, index=dias)
    velocidade_serie = pd.Series([7.0] * 30, index=dias)

    resultado_escalar = _simular_ruptura_sku(
        vendas_diarias=vendas_diarias, estoque_atual=50.0, estoque_minimo=5.0,
        velocidade_referencia=7.0, lead_time_dias=3, quantidade_minima_pedido=1, margem_estimada=10.0,
    )
    resultado_serie = _simular_ruptura_sku(
        vendas_diarias=vendas_diarias, estoque_atual=50.0, estoque_minimo=5.0,
        velocidade_referencia=velocidade_serie, lead_time_dias=3, quantidade_minima_pedido=1, margem_estimada=10.0,
    )
    assert resultado_escalar == resultado_serie


def test_simular_ruptura_sku_taxa_subestimada_no_comeco_piora_ou_iguala_a_simulacao():
    dias = pd.date_range("2026-01-01", periods=10, freq="D")
    vendas_diarias = pd.Series([10.0] * 10, index=dias)
    # taxa subestimada nos primeiros 5 dias (não dispara pedido a tempo) e
    # correta depois -- nunca pode sair MELHOR do que já usar a taxa certa
    # desde o início.
    velocidade_subestimada = pd.Series([1.0] * 5 + [10.0] * 5, index=dias)
    velocidade_correta = pd.Series([10.0] * 10, index=dias)

    resultado_subestimado = _simular_ruptura_sku(
        vendas_diarias=vendas_diarias, estoque_atual=20.0, estoque_minimo=0.0,
        velocidade_referencia=velocidade_subestimada, lead_time_dias=2, quantidade_minima_pedido=1, margem_estimada=5.0,
    )
    resultado_correto = _simular_ruptura_sku(
        vendas_diarias=vendas_diarias, estoque_atual=20.0, estoque_minimo=0.0,
        velocidade_referencia=velocidade_correta, lead_time_dias=2, quantidade_minima_pedido=1, margem_estimada=5.0,
    )
    assert resultado_subestimado["dias_ruptura_simulado"] >= resultado_correto["dias_ruptura_simulado"]


# ---------------------------------------------------------------------------
# Backtest comparativo em janela deslizante (Parte 2): baseline x novo
# ---------------------------------------------------------------------------
def _checkpoints_de_teste(dias_totais: pd.DatetimeIndex, janela_dias: int = 180, passo_dias: int = 7):
    hoje = dias_totais[-1] + pd.Timedelta(days=1)
    inicio = (hoje - pd.Timedelta(days=janela_dias)).normalize()
    return _checkpoints_rolling_origin(inicio, hoje.normalize(), passo_dias), hoje


def test_calcular_velocidades_rolling_origin_sem_vazamento_temporal():
    # Teste obrigatório (item 2.3 do plano da Fase 2): o valor calculado
    # para um checkpoint não pode depender do que acontece em/depois
    # desse checkpoint. Duas versões do histórico, idênticas até
    # "divergencia" e completamente diferentes depois.
    dias_totais = pd.date_range("2026-01-01", periods=200, freq="D")
    divergencia = pd.Timestamp("2026-04-01")

    quantidade_a = [5.0] * len(dias_totais)
    quantidade_b = [5.0 if d < divergencia else 500.0 for d in dias_totais]

    vendas_a = pd.DataFrame(
        {"data": dias_totais, "sku": "SKU_X", "canal": "Mercado Livre", "quantidade": quantidade_a, "preco_unitario": 10.0}
    )
    vendas_b = pd.DataFrame(
        {"data": dias_totais, "sku": "SKU_X", "canal": "Mercado Livre", "quantidade": quantidade_b, "preco_unitario": 10.0}
    )

    checkpoints, _ = _checkpoints_de_teste(dias_totais)
    checkpoints_antes = [c for c in checkpoints if c < divergencia]
    checkpoints_depois = [c for c in checkpoints if c >= divergencia]
    assert checkpoints_antes and checkpoints_depois  # a divergência precisa estar no meio da janela testada

    baseline_a, novo_a = _calcular_velocidades_rolling_origin(vendas_a, ["SKU_X"], {}, checkpoints, 180, None)
    baseline_b, novo_b = _calcular_velocidades_rolling_origin(vendas_b, ["SKU_X"], {}, checkpoints, 180, None)

    for c in checkpoints_antes:
        assert baseline_a["SKU_X"][c] == pytest.approx(baseline_b["SKU_X"][c]), f"baseline vazou em {c}"
        assert novo_a["SKU_X"][c] == pytest.approx(novo_b["SKU_X"][c]), f"novo método vazou em {c}"

    # Sanity: depois da divergência os valores TÊM que mudar — prova que o
    # teste acima não passaria "de qualquer jeito" (vacuamente) mesmo que
    # houvesse um vazamento real.
    assert any(abs(baseline_a["SKU_X"][c] - baseline_b["SKU_X"][c]) > 1.0 for c in checkpoints_depois)
    assert any(abs(novo_a["SKU_X"][c] - novo_b["SKU_X"][c]) > 1.0 for c in checkpoints_depois)


def test_executar_backtest_comparativo_detecta_honestamente_perda_em_tendencia_forte_sem_sazonalidade():
    # Achado real do backtest comparativo (não um bug do teste): em uma
    # série de crescimento linear forte, suave e sem nenhuma sazonalidade,
    # a `demanda_base` do método novo (mediana de uma janela de até 180
    # dias) fica ancorada ~90 dias atrás da tendência — o fator de
    # tendência (limitado a ±50%, ver `LIMITE_TENDENCIA_PERCENTUAL`) não
    # compensa isso inteiramente, enquanto a média móvel (recência maior,
    # janelas de 7/14/30 dias) acompanha melhor um crescimento sem ruído.
    # O critério de aprovação (2.6 do plano da Fase 2) existe exatamente
    # para isso: o backtest tem que mostrar esse tipo de perda sem
    # maquiagem, para o fallback automático da média móvel continuar
    # valendo nesse segmento — ver resumo final.
    dias = pd.date_range("2026-01-01", periods=300, freq="D")
    quantidade = [5.0 + 0.15 * i for i in range(len(dias))]
    vendas = pd.DataFrame(
        {"data": dias, "sku": "SKU_TENDENCIA", "canal": "Mercado Livre", "quantidade": quantidade, "preco_unitario": 20.0}
    )
    estoque = _estoque_df(
        [{"sku": "SKU_TENDENCIA", "produto": "P", "estoque_atual": 50000, "estoque_minimo": 0, "deposito": "Central"}]
    )
    fornecedores = _fornecedores_df(
        [
            {
                "sku": "SKU_TENDENCIA", "fornecedor": "F1", "lead_time_dias": 3, "lead_time_maximo_dias": 3,
                "quantidade_minima_pedido": 1, "custo_unitario": 10.0, "ativo": True,
            }
        ]
    )
    hoje = dias[-1] + pd.Timedelta(days=1)

    resultado = executar_backtest_comparativo(vendas, estoque, fornecedores, hoje=hoje, janela_dias=180, passo_dias=7)

    linha = resultado.por_sku.iloc[0]
    assert linha["wape_novo"] > linha["wape_baseline"]  # perda real, reportada sem maquiagem


def test_calcular_velocidades_rolling_origin_com_passo_diario_recupera_sazonalidade_semanal():
    # Com passo_dias=1 cada dia tem seu próprio checkpoint (sem forward-fill
    # borrando a variação dentro da semana — ver PREMISSAS_BACKTEST_COMPARATIVO),
    # então o fator sazonal semanal (segunda-feira = 3x o normal) deve
    # aparecer claramente na previsão do método novo: o erro médio em
    # segundas-feiras tem que ser bem menor que o da média móvel.
    dias_totais = pd.date_range("2026-01-01", periods=250, freq="D")
    quantidade = [30.0 if d.dayofweek == 0 else 10.0 for d in dias_totais]
    vendas = pd.DataFrame(
        {"data": dias_totais, "sku": "SKU_SAZONAL", "canal": "Mercado Livre", "quantidade": quantidade, "preco_unitario": 20.0}
    )

    checkpoints, hoje = _checkpoints_de_teste(dias_totais, janela_dias=180, passo_dias=1)
    baseline_por_sku, novo_por_sku = _calcular_velocidades_rolling_origin(
        vendas, ["SKU_SAZONAL"], {}, checkpoints, 180, None
    )

    segundas = [c for c in checkpoints if c.dayofweek == 0]
    erro_baseline_segundas = sum(abs(baseline_por_sku["SKU_SAZONAL"][c] - 30.0) for c in segundas) / len(segundas)
    erro_novo_segundas = sum(abs(novo_por_sku["SKU_SAZONAL"][c] - 30.0) for c in segundas) / len(segundas)
    assert erro_novo_segundas < erro_baseline_segundas


def test_executar_backtest_comparativo_estrutura_do_resultado():
    hoje = pd.Timestamp("2026-10-11")
    vendas = _vendas_constantes("SKU_X", "2026-04-01", n_dias=190, quantidade=10.0, preco_unitario=50.0)
    estoque = _estoque_df(
        [{"sku": "SKU_X", "produto": "Produto X", "estoque_atual": 300, "estoque_minimo": 0, "deposito": "Central", "categoria": "Cat A"}]
    )
    fornecedores = _fornecedores_df(
        [
            {
                "sku": "SKU_X", "fornecedor": "F1", "lead_time_dias": 3, "lead_time_maximo_dias": 3,
                "quantidade_minima_pedido": 1, "custo_unitario": 20.0, "ativo": True,
            }
        ]
    )

    resultado = executar_backtest_comparativo(vendas, estoque, fornecedores, hoje=hoje, janela_dias=180, passo_dias=7)

    colunas_esperadas = {
        "sku", "categoria", "wape_baseline", "wape_novo", "bias_baseline", "bias_novo",
        "dias_ruptura_real", "dias_ruptura_evitados_baseline", "dias_ruptura_evitados_novo",
        "r_evitado_ruptura_baseline", "r_evitado_ruptura_novo",
        "r_evitado_excesso_baseline", "r_evitado_excesso_novo",
        "r_negocio_total_baseline", "r_negocio_total_novo",
    }
    assert colunas_esperadas <= set(resultado.por_sku.columns)
    assert resultado.metodo_vencedor in {"novo", "baseline", "empate"}
    assert resultado.premissas == PREMISSAS_BACKTEST_COMPARATIVO
    assert resultado.premissas  # nunca vazio
    assert len(resultado.por_categoria) == 1
    assert resultado.por_categoria.iloc[0]["categoria"] == "Cat A"
    assert resultado.janela_dias == 180
    assert resultado.passo_dias == 7


def test_executar_backtest_comparativo_sem_nenhum_sku_nao_quebra():
    hoje = pd.Timestamp("2026-10-11")
    vendas = pd.DataFrame(columns=["data", "sku", "canal", "quantidade", "preco_unitario"]).astype(
        {"data": "datetime64[ns]", "quantidade": "int64", "preco_unitario": "float64"}
    )
    estoque = _estoque_df([]).reindex(columns=["sku", "produto", "estoque_atual", "estoque_minimo", "deposito"])
    fornecedores = _fornecedores_df([]).reindex(
        columns=["sku", "fornecedor", "lead_time_dias", "lead_time_maximo_dias", "quantidade_minima_pedido", "custo_unitario", "ativo"]
    )

    resultado = executar_backtest_comparativo(vendas, estoque, fornecedores, hoje=hoje, janela_dias=60, passo_dias=7)

    assert resultado.por_sku.empty
    assert resultado.por_categoria.empty
    assert resultado.totais["n_skus"] == 0
    assert resultado.metodo_vencedor == "empate"


def test_executar_backtest_comparativo_agrega_por_categoria_e_total_corretamente():
    hoje = pd.Timestamp("2026-10-11")
    vendas = pd.concat(
        [
            _vendas_constantes("SKU_A", "2026-04-01", n_dias=190, quantidade=10.0, preco_unitario=50.0),
            _vendas_constantes("SKU_B", "2026-04-01", n_dias=190, quantidade=5.0, preco_unitario=50.0),
        ],
        ignore_index=True,
    )
    estoque = _estoque_df(
        [
            {"sku": "SKU_A", "produto": "A", "estoque_atual": 300, "estoque_minimo": 0, "deposito": "Central", "categoria": "Eletrônicos"},
            {"sku": "SKU_B", "produto": "B", "estoque_atual": 150, "estoque_minimo": 0, "deposito": "Central", "categoria": "Eletrônicos"},
        ]
    )
    fornecedores = _fornecedores_df(
        [
            {
                "sku": "SKU_A", "fornecedor": "F1", "lead_time_dias": 3, "lead_time_maximo_dias": 3,
                "quantidade_minima_pedido": 1, "custo_unitario": 20.0, "ativo": True,
            },
            {
                "sku": "SKU_B", "fornecedor": "F1", "lead_time_dias": 3, "lead_time_maximo_dias": 3,
                "quantidade_minima_pedido": 1, "custo_unitario": 20.0, "ativo": True,
            },
        ]
    )

    resultado = executar_backtest_comparativo(vendas, estoque, fornecedores, hoje=hoje, janela_dias=180, passo_dias=7)

    categoria = resultado.por_categoria.iloc[0]
    assert categoria["categoria"] == "Eletrônicos"
    assert categoria["n_skus"] == 2

    soma_negocio_baseline = resultado.por_sku["r_negocio_total_baseline"].sum()
    soma_negocio_novo = resultado.por_sku["r_negocio_total_novo"].sum()
    assert categoria["r_negocio_total_baseline"] == pytest.approx(soma_negocio_baseline)
    assert categoria["r_negocio_total_novo"] == pytest.approx(soma_negocio_novo)
    assert resultado.totais["r_negocio_total_baseline"] == pytest.approx(soma_negocio_baseline)
    assert resultado.totais["r_negocio_total_novo"] == pytest.approx(soma_negocio_novo)
    assert resultado.totais["n_skus"] == 2
