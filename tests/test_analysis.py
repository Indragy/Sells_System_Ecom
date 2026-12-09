"""
Testes para src/analysis.py.

Cobre os 4 cenários pedidos:
  1. SKU sem vendas recentes
  2. SKU com estoque zerado
  3. SKU com múltiplos fornecedores
  4. SKU com estoque suficiente para os próximos 60 dias

Cada teste monta DataFrames mínimos em memória (sem depender dos CSVs em
/data) para isolar exatamente a regra de negócio testada.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from analysis import (  # noqa: E402
    ErroPrecificacao,
    analisar_skus,
    calcular_classe_abc,
    calcular_cobertura,
    calcular_data_ruptura,
    calcular_desvio_padrao_demanda_diaria,
    calcular_estoque_seguranca_estatistico,
    calcular_estoque_seguranca_fallback_pico_demanda,
    calcular_indicadores_financeiros,
    calcular_mensalizacao_compra,
    calcular_pico_demanda_diaria,
    calcular_ponto_pedido,
    calcular_preco_venda,
    calcular_quantidade_sugerida,
    calcular_velocidade_vendas,
    classificar_urgencia,
    comparar_fornecedores,
    escolher_metodo_estoque_seguranca,
    reconstruir_estoque_retroativo,
)

HOJE = pd.Timestamp("2026-09-17")


def _vendas_df(linhas: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(linhas)
    df["data"] = pd.to_datetime(df["data"])
    return df


def _estoque_df(linhas: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(linhas)


def _fornecedores_df(linhas: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(linhas)


# ---------------------------------------------------------------------------
# 1. SKU sem vendas recentes
# ---------------------------------------------------------------------------
def test_sku_sem_vendas_recentes_tem_velocidade_zero_e_sem_cobertura():
    vendas = _vendas_df(
        [
            # única venda há 90 dias, fora de todas as janelas (7/14/30 dias)
            {"data": "2026-06-19", "sku": "SKU_X", "canal": "Mercado Livre", "quantidade": 5, "preco_unitario": 10.0},
        ]
    )

    velocidades = calcular_velocidade_vendas(vendas, HOJE)

    assert velocidades.loc["SKU_X", "velocidade_7d_total"] == 0.0
    assert velocidades.loc["SKU_X", "velocidade_30d_total"] == 0.0
    assert velocidades.loc["SKU_X", "velocidade_referencia"] == 0.0

    # sem velocidade, cobertura e data de ruptura não são calculáveis (None, não erro/infinito)
    cobertura = calcular_cobertura(estoque_atual=50, velocidade_referencia=0.0)
    assert cobertura is None
    assert calcular_data_ruptura(HOJE, cobertura) is None


def test_sku_sem_vendas_recentes_com_estoque_e_classificado_como_excesso():
    urgencia = classificar_urgencia(
        estoque_atual=50,
        velocidade_referencia=0.0,
        cobertura_dias=None,
        lead_time_dias=15,
        ponto_pedido=10.0,
    )
    assert urgencia == "Excesso"


def test_sku_sem_vendas_e_sem_estoque_e_sem_giro_nao_excesso():
    urgencia = classificar_urgencia(
        estoque_atual=0,
        velocidade_referencia=0.0,
        cobertura_dias=None,
        lead_time_dias=15,
        ponto_pedido=10.0,
    )
    assert urgencia == "Sem Giro"


# ---------------------------------------------------------------------------
# 2. SKU com estoque zerado
# ---------------------------------------------------------------------------
def test_sku_estoque_zerado_com_demanda_ativa_e_critico():
    urgencia = classificar_urgencia(
        estoque_atual=0,
        velocidade_referencia=3.0,
        cobertura_dias=0.0,
        lead_time_dias=10,
        ponto_pedido=40.0,
    )
    assert urgencia == "Crítico"


def test_sku_estoque_zerado_sugere_compra_respeitando_moq():
    ponto_pedido = calcular_ponto_pedido(velocidade_referencia=3.0, lead_time_dias=10, estoque_seguranca=5)
    quantidade = calcular_quantidade_sugerida(
        estoque_atual=0,
        velocidade_referencia=3.0,
        ponto_pedido=ponto_pedido,
        estoque_seguranca=5,
        quantidade_minima_pedido=200,  # MOQ bem maior que a necessidade calculada
    )
    # necessidade bruta = 3*30 + 5 - 0 = 95, mas MOQ é 200 -> deve respeitar o MOQ
    assert quantidade == 200


def test_sku_estoque_zerado_end_to_end_via_analisar_skus():
    vendas = _vendas_df(
        [
            {"data": "2026-09-10", "sku": "SKU_ZERADO", "canal": "Mercado Livre", "quantidade": 4, "preco_unitario": 50.0},
            {"data": "2026-09-12", "sku": "SKU_ZERADO", "canal": "Shopee", "quantidade": 3, "preco_unitario": 48.0},
        ]
    )
    estoque = _estoque_df(
        [{"sku": "SKU_ZERADO", "produto": "Produto Zerado", "estoque_atual": 0, "estoque_minimo": 5, "deposito": "Central"}]
    )
    fornecedores = _fornecedores_df(
        [
            {
                "sku": "SKU_ZERADO",
                "fornecedor": "Fornecedor Único",
                "lead_time_dias": 10,
                "quantidade_minima_pedido": 20,
                "custo_unitario": 15.0,
                "ativo": True,
            }
        ]
    )

    resultado = analisar_skus(vendas, estoque, fornecedores, hoje=HOJE)
    linha = resultado.resumo.set_index("sku").loc["SKU_ZERADO"]

    assert linha["urgencia"] == "Crítico"
    assert linha["quantidade_sugerida"] > 0
    assert linha["cobertura_dias"] == 0.0


# ---------------------------------------------------------------------------
# 3. SKU com múltiplos fornecedores
# ---------------------------------------------------------------------------
def test_comparar_fornecedores_calcula_margem_de_cada_um():
    fornecedores_sku = _fornecedores_df(
        [
            {"sku": "SKU_MULTI", "fornecedor": "Fornecedor A", "lead_time_dias": 10, "quantidade_minima_pedido": 50, "custo_unitario": 20.0, "ativo": True},
            {"sku": "SKU_MULTI", "fornecedor": "Fornecedor B", "lead_time_dias": 25, "quantidade_minima_pedido": 100, "custo_unitario": 15.0, "ativo": True},
        ]
    )

    tabela = comparar_fornecedores(fornecedores_sku, preco_venda_medio=30.0)

    assert len(tabela) == 2
    # ordenado por custo unitário crescente -> Fornecedor B (mais barato) primeiro
    assert tabela.iloc[0]["fornecedor"] == "Fornecedor B"
    assert tabela.iloc[0]["margem_estimada"] == pytest.approx(15.0)
    assert tabela.iloc[0]["margem_percentual"] == pytest.approx(0.5)
    assert tabela.iloc[1]["fornecedor"] == "Fornecedor A"
    assert tabela.iloc[1]["margem_estimada"] == pytest.approx(10.0)


def test_analisar_skus_recomenda_fornecedor_mais_barato_e_registra_comparativo():
    vendas = _vendas_df(
        [
            {"data": "2026-09-10", "sku": "SKU_MULTI", "canal": "Mercado Livre", "quantidade": 5, "preco_unitario": 30.0},
        ]
    )
    estoque = _estoque_df(
        [{"sku": "SKU_MULTI", "produto": "Produto Multi Fornecedor", "estoque_atual": 100, "estoque_minimo": 10, "deposito": "Central"}]
    )
    fornecedores = _fornecedores_df(
        [
            {"sku": "SKU_MULTI", "fornecedor": "Fornecedor A", "lead_time_dias": 10, "quantidade_minima_pedido": 50, "custo_unitario": 20.0, "ativo": True},
            {"sku": "SKU_MULTI", "fornecedor": "Fornecedor B", "lead_time_dias": 25, "quantidade_minima_pedido": 100, "custo_unitario": 15.0, "ativo": True},
        ]
    )

    resultado = analisar_skus(vendas, estoque, fornecedores, hoje=HOJE)
    linha = resultado.resumo.set_index("sku").loc["SKU_MULTI"]

    assert linha["n_fornecedores"] == 2
    assert bool(linha["tem_multiplos_fornecedores"]) is True
    assert linha["fornecedor_recomendado"] == "Fornecedor B"  # mais barato
    assert "SKU_MULTI" in resultado.comparativo_fornecedores
    assert len(resultado.comparativo_fornecedores["SKU_MULTI"]) == 2


# ---------------------------------------------------------------------------
# 4. SKU com estoque suficiente para os próximos 60 dias
# ---------------------------------------------------------------------------
def test_sku_com_60_dias_de_cobertura_nao_gera_sugestao_de_compra():
    velocidade_referencia = 2.0
    estoque_atual = int(velocidade_referencia * 60)  # exatamente 60 dias de cobertura

    ponto_pedido = calcular_ponto_pedido(velocidade_referencia, lead_time_dias=15, estoque_seguranca=10)
    quantidade = calcular_quantidade_sugerida(
        estoque_atual=estoque_atual,
        velocidade_referencia=velocidade_referencia,
        ponto_pedido=ponto_pedido,
        estoque_seguranca=10,
        quantidade_minima_pedido=50,
    )
    urgencia = classificar_urgencia(
        estoque_atual=estoque_atual,
        velocidade_referencia=velocidade_referencia,
        cobertura_dias=calcular_cobertura(estoque_atual, velocidade_referencia),
        lead_time_dias=15,
        ponto_pedido=ponto_pedido,
    )

    assert quantidade == 0
    assert urgencia in {"OK", "Excesso"}


def test_sku_com_estoque_excedente_end_to_end_e_classificado_sem_acao():
    vendas = _vendas_df(
        [
            {"data": d, "sku": "SKU_FOLGADO", "canal": "Mercado Livre", "quantidade": 1, "preco_unitario": 25.0}
            for d in pd.date_range("2026-08-19", "2026-09-16", freq="3D").strftime("%Y-%m-%d")
        ]
    )
    estoque = _estoque_df(
        [{"sku": "SKU_FOLGADO", "produto": "Produto com Estoque Alto", "estoque_atual": 500, "estoque_minimo": 5, "deposito": "Central"}]
    )
    fornecedores = _fornecedores_df(
        [
            {
                "sku": "SKU_FOLGADO",
                "fornecedor": "Fornecedor Único",
                "lead_time_dias": 10,
                "quantidade_minima_pedido": 30,
                "custo_unitario": 12.0,
                "ativo": True,
            }
        ]
    )

    resultado = analisar_skus(vendas, estoque, fornecedores, hoje=HOJE)
    linha = resultado.resumo.set_index("sku").loc["SKU_FOLGADO"]

    assert linha["cobertura_dias"] > 60
    assert linha["quantidade_sugerida"] == 0
    assert linha["urgencia"] == "Excesso"


# ---------------------------------------------------------------------------
# 5. Indicadores financeiros (faturamento x custo das compras sugeridas)
# ---------------------------------------------------------------------------
def test_compra_dentro_da_margem_saudavel_e_classificada_como_saudavel():
    vendas = _vendas_df(
        [
            {"data": "2026-08-01", "sku": "SKU_A", "canal": "Mercado Livre", "quantidade": 10, "preco_unitario": 100.0},
            {"data": "2026-08-30", "sku": "SKU_A", "canal": "Mercado Livre", "quantidade": 10, "preco_unitario": 100.0},
        ]
    )
    resumo = pd.DataFrame({"quantidade_sugerida": [50], "custo_estimado_compra": [1000.0]})

    financeiro = calcular_indicadores_financeiros(vendas, resumo)

    assert financeiro["faturamento_total_periodo"] == pytest.approx(2000.0)
    assert financeiro["custo_total_compras_sugeridas"] == pytest.approx(1000.0)
    assert financeiro["classificacao_saude_compra"] == "saudavel"
    assert financeiro["saldo_projetado_apos_compras"] > 0


def test_compra_mais_cara_que_faturamento_projetado_e_classificada_como_critica():
    vendas = _vendas_df(
        [
            {"data": "2026-08-01", "sku": "SKU_A", "canal": "Mercado Livre", "quantidade": 1, "preco_unitario": 10.0},
            {"data": "2026-08-30", "sku": "SKU_A", "canal": "Mercado Livre", "quantidade": 1, "preco_unitario": 10.0},
        ]
    )
    resumo = pd.DataFrame({"quantidade_sugerida": [100], "custo_estimado_compra": [50_000.0]})

    financeiro = calcular_indicadores_financeiros(vendas, resumo)

    assert financeiro["classificacao_saude_compra"] == "critico"
    assert financeiro["percentual_faturamento_comprometido"] > 100
    assert financeiro["saldo_projetado_apos_compras"] < 0


def test_sem_vendas_no_periodo_fica_sem_referencia_em_vez_de_dividir_por_zero():
    vendas_vazias = pd.DataFrame({"data": pd.to_datetime([]), "sku": [], "canal": [], "quantidade": [], "preco_unitario": []})
    resumo = pd.DataFrame({"quantidade_sugerida": [10], "custo_estimado_compra": [100.0]})

    financeiro = calcular_indicadores_financeiros(vendas_vazias, resumo)

    assert financeiro["faturamento_total_periodo"] == 0.0
    assert financeiro["percentual_faturamento_comprometido"] is None
    assert financeiro["classificacao_saude_compra"] == "sem_referencia"


def test_analisar_skus_inclui_indicadores_financeiros_no_resultado():
    vendas = _vendas_df(
        [
            {"data": "2026-09-10", "sku": "SKU_A", "canal": "Mercado Livre", "quantidade": 5, "preco_unitario": 50.0},
        ]
    )
    estoque = _estoque_df(
        [{"sku": "SKU_A", "produto": "Produto A", "estoque_atual": 0, "estoque_minimo": 5, "deposito": "Central"}]
    )
    fornecedores = _fornecedores_df(
        [
            {
                "sku": "SKU_A",
                "fornecedor": "Fornecedor Único",
                "lead_time_dias": 10,
                "quantidade_minima_pedido": 20,
                "custo_unitario": 15.0,
                "ativo": True,
            }
        ]
    )

    resultado = analisar_skus(vendas, estoque, fornecedores, hoje=HOJE)

    assert "faturamento_total_periodo" in resultado.financeiro
    assert "classificacao_saude_compra" in resultado.financeiro


# ---------------------------------------------------------------------------
# 6. Mensalização de compras infladas por MOQ (pedido mínimo do fornecedor)
# ---------------------------------------------------------------------------
def test_compra_que_dura_muito_mais_que_o_horizonte_e_mensalizada_para_baixo():
    # MOQ obriga comprar 500 unidades de um item que vende ~0.81/dia — a compra
    # dura ~617 dias. Cobrar o custo inteiro contra só 30 dias é injusto.
    dias_cobertura, custo_mensalizado = calcular_mensalizacao_compra(
        quantidade_sugerida=500, velocidade_referencia=0.81, custo_estimado_compra=4675.0
    )
    assert dias_cobertura == pytest.approx(500 / 0.81)
    assert custo_mensalizado < 4675.0
    assert custo_mensalizado == pytest.approx(4675.0 * (30 / (500 / 0.81)))


def test_compra_que_dura_exatamente_o_horizonte_nao_e_descontada():
    dias_cobertura, custo_mensalizado = calcular_mensalizacao_compra(
        quantidade_sugerida=21, velocidade_referencia=0.7, custo_estimado_compra=1033.0
    )
    assert dias_cobertura == pytest.approx(30.0, abs=0.1)
    assert custo_mensalizado == pytest.approx(1033.0)


def test_compra_sem_velocidade_de_venda_usa_custo_cheio_por_seguranca():
    dias_cobertura, custo_mensalizado = calcular_mensalizacao_compra(
        quantidade_sugerida=10, velocidade_referencia=0.0, custo_estimado_compra=500.0
    )
    assert dias_cobertura is None
    assert custo_mensalizado == pytest.approx(500.0)


def test_saude_financeira_usa_custo_mensalizado_nao_o_desembolso_bruto():
    # Faturamento baixo, mas a única compra sugerida tem MOQ alto e dura muitos
    # meses: o desembolso imediato pareceria "impagável" contra 30 dias de
    # faturamento, mas o impacto mensal real é pequeno — não deveria dar "crítico".
    vendas = _vendas_df(
        [
            {"data": "2026-08-01", "sku": "SKU_MOQ", "canal": "Mercado Livre", "quantidade": 50, "preco_unitario": 100.0},
            {"data": "2026-08-30", "sku": "SKU_MOQ", "canal": "Mercado Livre", "quantidade": 50, "preco_unitario": 100.0},
        ]
    )
    resumo = pd.DataFrame(
        {
            "quantidade_sugerida": [500],
            "custo_estimado_compra": [4675.0],
            "custo_mensalizado_compra": [227.20],
        }
    )

    financeiro = calcular_indicadores_financeiros(vendas, resumo)

    assert financeiro["custo_total_compras_sugeridas"] == pytest.approx(4675.0)
    assert financeiro["custo_mensalizado_compras_sugeridas"] == pytest.approx(227.20)
    # Contra o desembolso bruto (R$4.675) o faturamento projetado (R$10.000)
    # já daria "crítico" seria falso positivo; usando o custo mensalizado
    # (R$227,20) a classificação correta é "saudável".
    assert financeiro["classificacao_saude_compra"] == "saudavel"
    assert financeiro["saldo_projetado_apos_compras"] > 0


def test_analisar_skus_calcula_dias_cobertura_e_custo_mensalizado_por_sku():
    vendas = _vendas_df(
        [
            {"data": d, "sku": "SKU_MOQ", "canal": "Mercado Livre", "quantidade": 1, "preco_unitario": 50.0}
            for d in pd.date_range("2026-08-18", "2026-09-16", freq="1D").strftime("%Y-%m-%d")
        ]
    )
    estoque = _estoque_df(
        [{"sku": "SKU_MOQ", "produto": "Produto com MOQ alto", "estoque_atual": 0, "estoque_minimo": 5, "deposito": "Central"}]
    )
    fornecedores = _fornecedores_df(
        [
            {
                "sku": "SKU_MOQ",
                "fornecedor": "Fornecedor MOQ Alto",
                "lead_time_dias": 10,
                "quantidade_minima_pedido": 500,
                "custo_unitario": 9.35,
                "ativo": True,
            }
        ]
    )

    resultado = analisar_skus(vendas, estoque, fornecedores, hoje=HOJE)
    linha = resultado.resumo.set_index("sku").loc["SKU_MOQ"]

    assert linha["quantidade_sugerida"] == 500  # imposto pelo MOQ
    assert linha["dias_cobertura_compra_sugerida"] > 100
    assert linha["custo_mensalizado_compra"] < linha["custo_estimado_compra"]


# ---------------------------------------------------------------------------
# 7. Horizonte de reposição nunca pode ser menor que o lead time do fornecedor
# ---------------------------------------------------------------------------
def test_quantidade_sugerida_nao_zera_quando_lead_time_passa_do_horizonte_padrao():
    # Regressão: calcular_ponto_pedido já usa lead_time_dias, mas
    # calcular_quantidade_sugerida usava sempre um horizonte fixo de 30 dias.
    # Com lead_time_dias > 30, um SKU podia estar abaixo do ponto de pedido
    # (logo "Atenção"/"Crítico") e ainda assim receber quantidade_sugerida == 0,
    # sumindo silenciosamente da lista de compras sugeridas.
    velocidade_referencia = 0.89
    estoque_atual = 67
    estoque_seguranca = 29
    lead_time_dias = 50

    ponto_pedido = calcular_ponto_pedido(velocidade_referencia, lead_time_dias, estoque_seguranca)
    assert estoque_atual <= ponto_pedido  # pré-condição do cenário: já no ponto de pedido

    urgencia = classificar_urgencia(
        estoque_atual=estoque_atual,
        velocidade_referencia=velocidade_referencia,
        cobertura_dias=calcular_cobertura(estoque_atual, velocidade_referencia),
        lead_time_dias=lead_time_dias,
        ponto_pedido=ponto_pedido,
    )
    assert urgencia == "Atenção"

    quantidade = calcular_quantidade_sugerida(
        estoque_atual=estoque_atual,
        velocidade_referencia=velocidade_referencia,
        ponto_pedido=ponto_pedido,
        estoque_seguranca=estoque_seguranca,
        quantidade_minima_pedido=1,
        lead_time_dias=lead_time_dias,
    )
    assert quantidade > 0  # antes da correção: 0, mesmo estando em "Atenção"


def test_analisar_skus_nao_deixa_sku_em_atencao_sumir_das_compras_sugeridas():
    # Mesmo cenário do teste acima, mas de ponta a ponta via analisar_skus,
    # reproduzindo o BUG 4 do relatório de auditoria (SKU "Atenção" ausente
    # da tabela de Compras Sugeridas sem nenhuma explicação).
    vendas = _vendas_df(
        [
            {"data": d, "sku": "SKU_LEAD_LONGO", "canal": "Mercado Livre", "quantidade": 1, "preco_unitario": 40.0}
            for d in pd.date_range("2026-08-18", "2026-09-16", freq="1D").strftime("%Y-%m-%d")
        ]
    )
    estoque = _estoque_df(
        [{"sku": "SKU_LEAD_LONGO", "produto": "Produto com Lead Time Longo", "estoque_atual": 67, "estoque_minimo": 29, "deposito": "Central"}]
    )
    fornecedores = _fornecedores_df(
        [
            {
                "sku": "SKU_LEAD_LONGO",
                "fornecedor": "Fornecedor Distante",
                "lead_time_dias": 50,
                "quantidade_minima_pedido": 1,
                "custo_unitario": 10.0,
                "ativo": True,
            }
        ]
    )

    resultado = analisar_skus(vendas, estoque, fornecedores, hoje=HOJE)
    linha = resultado.resumo.set_index("sku").loc["SKU_LEAD_LONGO"]

    assert linha["urgencia"] == "Atenção"
    assert linha["quantidade_sugerida"] > 0


# ---------------------------------------------------------------------------
# calcular_preco_venda (precificação reversa: margem desejada -> preço)
# ---------------------------------------------------------------------------
def test_calcular_preco_venda_reproduz_o_exemplo_real_da_planilha():
    # Mesmo exemplo da planilha enviada pelo usuário (Jogo de Panelas,
    # Mercado Livre Clássico): custo 89,90, frete de entrada + impostos
    # somando 3%, embalagem 1,80, frete grátis obrigatório 22,00,
    # despesas 26,125%, comissão 13%, margem desejada 15% -> R$ 253,73.
    resultado = calcular_preco_venda(
        custo_produto=89.90,
        margem_desejada_percentual=15,
        despesas_percentual=26.125,
        comissao_percentual=13,
        taxa_fixa_canal=22.00,
        embalagem_reais=1.80,
        frete_entrada_percentual=3,
        impostos_compra_percentual=0,
    )
    assert resultado["custo_aquisicao_reais"] == pytest.approx(92.597, abs=0.001)
    assert resultado["custos_reais_por_unidade"] == pytest.approx(116.397, abs=0.001)
    assert resultado["preco_venda_reais"] == pytest.approx(253.73, abs=0.01)


def test_calcular_preco_venda_margem_zero_e_o_preco_minimo():
    resultado_margem_zero = calcular_preco_venda(
        custo_produto=100, margem_desejada_percentual=0, despesas_percentual=20, comissao_percentual=10
    )
    resultado_com_margem = calcular_preco_venda(
        custo_produto=100, margem_desejada_percentual=15, despesas_percentual=20, comissao_percentual=10
    )
    assert resultado_margem_zero["preco_venda_reais"] == pytest.approx(
        resultado_com_margem["preco_minimo_reais"]
    )
    assert resultado_com_margem["preco_venda_reais"] > resultado_margem_zero["preco_venda_reais"]


def test_calcular_preco_venda_lucro_bate_com_a_prova_reversa():
    # "Prova real" da própria planilha: lucro = preço - custos em R$ -
    # preço x (despesas% + comissão%); margem = lucro / preço.
    resultado = calcular_preco_venda(
        custo_produto=50, margem_desejada_percentual=20, despesas_percentual=10, comissao_percentual=13
    )
    preco = resultado["preco_venda_reais"]
    lucro_esperado = preco - resultado["custos_reais_por_unidade"] - preco * 0.23
    assert resultado["lucro_reais_por_unidade"] == pytest.approx(lucro_esperado)
    margem_real = resultado["lucro_reais_por_unidade"] / preco * 100
    assert margem_real == pytest.approx(20, abs=0.01)


def test_calcular_preco_venda_percentuais_somando_100_ou_mais_levanta_erro():
    with pytest.raises(ErroPrecificacao):
        calcular_preco_venda(
            custo_produto=50, margem_desejada_percentual=60, despesas_percentual=20, comissao_percentual=20
        )


def test_calcular_preco_venda_sem_canal_nem_frete_funciona_so_com_custo_e_margem():
    resultado = calcular_preco_venda(custo_produto=100, margem_desejada_percentual=20)
    assert resultado["preco_venda_reais"] == pytest.approx(125.0)


# ---------------------------------------------------------------------------
# Fase 1, item 5: estoque de segurança calculado, com override manual
# ---------------------------------------------------------------------------
def test_escolher_metodo_estoque_seguranca_respeita_o_limiar_de_30_dias():
    assert escolher_metodo_estoque_seguranca(29) == "fallback_pico_demanda"
    assert escolher_metodo_estoque_seguranca(30) == "estatistico"
    assert escolher_metodo_estoque_seguranca(0) == "fallback_pico_demanda"


def test_calcular_estoque_seguranca_estatistico_formula_z_sigma_raiz_lead_time():
    # z(A)=1.645, desvio=2, lead_time=9 dias -> 1.645 * 2 * 3 = 9.87
    resultado = calcular_estoque_seguranca_estatistico(
        desvio_padrao_demanda_diaria=2.0, lead_time_dias=9, classe_abc="A"
    )
    assert resultado == pytest.approx(9.87)
    # classe C (z menor) produz um buffer menor que classe A nas mesmas condições
    resultado_c = calcular_estoque_seguranca_estatistico(
        desvio_padrao_demanda_diaria=2.0, lead_time_dias=9, classe_abc="C"
    )
    assert resultado_c < resultado


def test_calcular_estoque_seguranca_fallback_pico_demanda_formula():
    # pico 5/dia, lead_time_maximo 12 dias, demanda planejada 4/dia, lead_time normal 10 dias
    # -> 5*12 - 4*10 = 20 (abaixo do teto 1,65*4*raiz(12) = 22,9)
    resultado = calcular_estoque_seguranca_fallback_pico_demanda(
        pico_demanda_diaria=5.0, lead_time_maximo_dias=12, demanda_diaria_planejada=4.0, lead_time_dias=10
    )
    assert resultado == pytest.approx(20.0)


def test_calcular_estoque_seguranca_fallback_tem_teto_para_sku_novo():
    # pico 10/dia sustentado por 20 dias daria 160 (40 dias de venda);
    # o teto é 1,65 * 4 * raiz(20) = 29,5.
    resultado = calcular_estoque_seguranca_fallback_pico_demanda(
        pico_demanda_diaria=10.0, lead_time_maximo_dias=20, demanda_diaria_planejada=4.0, lead_time_dias=10
    )
    assert resultado == pytest.approx(1.65 * 4 * 20**0.5)


def test_calcular_estoque_seguranca_fallback_nunca_fica_negativo():
    # quando o consumo esperado no lead time normal supera o pior caso, o
    # buffer é 0 (não negativo) — não existe "estoque de segurança negativo".
    resultado = calcular_estoque_seguranca_fallback_pico_demanda(
        pico_demanda_diaria=1.0, lead_time_maximo_dias=5, demanda_diaria_planejada=10.0, lead_time_dias=10
    )
    assert resultado == 0.0


def test_calcular_classe_abc_por_participacao_acumulada_no_faturamento():
    # 10 SKUs, faturamento 1000, 900, ..., 100 (total 5500). Participação
    # acumulada ANTES de cada um: 0%, 18,2%, 34,5%, 49,1%, 61,8%, 72,7% (ainda
    # < 80% -> A), 81,8%, 89,1%, 94,5% (< 95% -> B), 98,2% (-> C).
    # A regra antiga (20%/30%/50% por contagem de SKU) dava A só para 2.
    linhas = []
    for i in range(10):
        linhas.append(
            {
                "data": "2026-09-01",
                "sku": f"SKU{i}",
                "canal": "Mercado Livre",
                "quantidade": 10 - i,  # faturamento decrescente: SKU0 > SKU1 > ... > SKU9
                "preco_unitario": 100.0,
            }
        )
    vendas = _vendas_df(linhas)
    classes = calcular_classe_abc(vendas)

    assert all(classes[f"SKU{i}"] == "A" for i in range(0, 6))
    assert all(classes[f"SKU{i}"] == "B" for i in range(6, 9))
    assert classes["SKU9"] == "C"


def _vendas_vazio() -> pd.DataFrame:
    return pd.DataFrame(columns=["data", "sku", "canal", "quantidade", "preco_unitario"]).astype(
        {"data": "datetime64[ns]", "quantidade": "int64", "preco_unitario": "float64"}
    )


def test_calcular_classe_abc_sem_vendas_devolve_serie_vazia():
    assert calcular_classe_abc(_vendas_vazio()).empty


def test_calcular_desvio_padrao_e_pico_demanda_diaria_contam_dias_sem_venda_como_zero():
    # vendas só em 2 dos últimos 90 dias -> desvio-padrão deve refletir os
    # ~88 dias de demanda zero, não só os 2 dias com venda.
    vendas = _vendas_df(
        [
            {"data": "2026-09-01", "sku": "SKU_X", "canal": "Mercado Livre", "quantidade": 100, "preco_unitario": 10.0},
            {"data": "2026-09-05", "sku": "SKU_X", "canal": "Mercado Livre", "quantidade": 100, "preco_unitario": 10.0},
        ]
    )
    vendas_sku = vendas[vendas["sku"] == "SKU_X"]
    pico = calcular_pico_demanda_diaria(vendas_sku, HOJE)
    desvio = calcular_desvio_padrao_demanda_diaria(vendas_sku, HOJE)

    assert pico == 100.0
    # com a maioria dos ~90 dias em 0 e só 2 dias em 100, o desvio-padrão é
    # bem alto (longe de 0, que seria o caso se os dias sem venda fossem
    # ignorados em vez de contados como 0).
    assert desvio > 10.0


def test_calcular_desvio_padrao_sem_nenhuma_venda_na_janela_e_zero():
    vendas_vazio = _vendas_vazio()
    assert calcular_desvio_padrao_demanda_diaria(vendas_vazio, HOJE) == 0.0
    assert calcular_pico_demanda_diaria(vendas_vazio, HOJE) == 0.0


def _fornecedor_unico(sku="SKU_X", lead_time_dias=10, lead_time_maximo_dias=None, custo_unitario=20.0):
    return _fornecedores_df(
        [
            {
                "sku": sku,
                "fornecedor": "Fornecedor Único",
                "lead_time_dias": lead_time_dias,
                "lead_time_maximo_dias": lead_time_maximo_dias if lead_time_maximo_dias is not None else lead_time_dias,
                "quantidade_minima_pedido": 1,
                "custo_unitario": custo_unitario,
                "ativo": True,
            }
        ]
    )


def test_estoque_minimo_manual_mesmo_zero_nunca_e_sobrescrito_pelo_calculo():
    vendas = _vendas_df(
        [
            {"data": "2026-09-10", "sku": "SKU_X", "canal": "Mercado Livre", "quantidade": 5, "preco_unitario": 20.0},
        ]
    )
    estoque = _estoque_df(
        [{"sku": "SKU_X", "produto": "Produto X", "estoque_atual": 50, "estoque_minimo": 0, "deposito": "Central"}]
    )
    resultado = analisar_skus(vendas, estoque, _fornecedor_unico(), hoje=HOJE)

    linha = resultado.resumo.iloc[0]
    assert linha["estoque_minimo"] == 0
    assert linha["estoque_minimo_origem"] == "manual"


def test_estoque_minimo_ausente_com_historico_longo_usa_metodo_estatistico():
    # histórico de venda começando bem antes do limiar de 30 dias.
    vendas = _vendas_df(
        [
            {"data": "2026-07-01", "sku": "SKU_X", "canal": "Mercado Livre", "quantidade": 5, "preco_unitario": 20.0},
            {"data": "2026-08-15", "sku": "SKU_X", "canal": "Mercado Livre", "quantidade": 8, "preco_unitario": 20.0},
            {"data": "2026-09-10", "sku": "SKU_X", "canal": "Mercado Livre", "quantidade": 3, "preco_unitario": 20.0},
        ]
    )
    estoque = _estoque_df(
        [{"sku": "SKU_X", "produto": "Produto X", "estoque_atual": 50, "estoque_minimo": pd.NA, "deposito": "Central"}]
    )
    estoque["estoque_minimo"] = estoque["estoque_minimo"].astype("Int64")
    resultado = analisar_skus(vendas, estoque, _fornecedor_unico(), hoje=HOJE)

    linha = resultado.resumo.iloc[0]
    assert linha["estoque_minimo_origem"] == "calculado_estatistico"
    assert linha["estoque_minimo"] >= 0


def test_estoque_minimo_ausente_com_historico_curto_usa_fallback_pico_demanda():
    # primeira venda há só 5 dias -> bem abaixo do limiar de 30 dias.
    vendas = _vendas_df(
        [
            {"data": "2026-09-12", "sku": "SKU_X", "canal": "Mercado Livre", "quantidade": 20, "preco_unitario": 20.0},
            {"data": "2026-09-14", "sku": "SKU_X", "canal": "Mercado Livre", "quantidade": 5, "preco_unitario": 20.0},
        ]
    )
    estoque = _estoque_df(
        [{"sku": "SKU_X", "produto": "Produto X", "estoque_atual": 50, "estoque_minimo": pd.NA, "deposito": "Central"}]
    )
    estoque["estoque_minimo"] = estoque["estoque_minimo"].astype("Int64")
    resultado = analisar_skus(vendas, estoque, _fornecedor_unico(lead_time_maximo_dias=20), hoje=HOJE)

    linha = resultado.resumo.iloc[0]
    assert linha["estoque_minimo_origem"] == "calculado_fallback_pico_demanda"
    assert linha["estoque_minimo"] >= 0


# ---------------------------------------------------------------------------
# Fase 1, item 6: capital imobilizado e excesso por SKU
# ---------------------------------------------------------------------------
def test_sku_em_excesso_tem_valor_em_excesso_igual_ao_valor_em_estoque():
    # sem nenhuma venda recente e com estoque em mãos -> classificado "Excesso"
    # (ver classificar_urgencia).
    vendas = _vendas_vazio()
    estoque = _estoque_df(
        [{"sku": "SKU_PARADO", "produto": "Produto Parado", "estoque_atual": 100, "estoque_minimo": 0, "deposito": "Central"}]
    )
    resultado = analisar_skus(vendas, estoque, _fornecedor_unico(sku="SKU_PARADO", custo_unitario=12.5), hoje=HOJE)

    linha = resultado.resumo.iloc[0]
    assert linha["urgencia"] == "Excesso"
    assert linha["valor_em_estoque_reais"] == pytest.approx(1250.0)  # 100 * 12.5
    assert linha["valor_em_excesso_reais"] == pytest.approx(linha["valor_em_estoque_reais"])


def test_sku_nao_excesso_tem_valor_em_excesso_zero_mas_capital_imobilizado_positivo():
    vendas = _vendas_df(
        [
            {"data": "2026-09-16", "sku": "SKU_OK", "canal": "Mercado Livre", "quantidade": 2, "preco_unitario": 50.0},
        ]
    )
    estoque = _estoque_df(
        [{"sku": "SKU_OK", "produto": "Produto OK", "estoque_atual": 10, "estoque_minimo": 0, "deposito": "Central"}]
    )
    resultado = analisar_skus(vendas, estoque, _fornecedor_unico(sku="SKU_OK", custo_unitario=12.5), hoje=HOJE)

    linha = resultado.resumo.iloc[0]
    assert linha["urgencia"] != "Excesso"
    assert linha["valor_em_estoque_reais"] == pytest.approx(125.0)  # 10 * 12.5
    assert linha["valor_em_excesso_reais"] == 0.0


def test_capital_imobilizado_agregado_bate_com_a_soma_manual_dos_skus():
    vendas = _vendas_vazio()
    estoque = _estoque_df(
        [
            {"sku": "SKU_A", "produto": "A", "estoque_atual": 100, "estoque_minimo": 0, "deposito": "Central"},
            {"sku": "SKU_B", "produto": "B", "estoque_atual": 50, "estoque_minimo": 0, "deposito": "Central"},
        ]
    )
    fornecedores = _fornecedores_df(
        [
            {
                "sku": "SKU_A", "fornecedor": "F1", "lead_time_dias": 10, "lead_time_maximo_dias": 10,
                "quantidade_minima_pedido": 1, "custo_unitario": 10.0, "ativo": True,
            },
            {
                "sku": "SKU_B", "fornecedor": "F1", "lead_time_dias": 10, "lead_time_maximo_dias": 10,
                "quantidade_minima_pedido": 1, "custo_unitario": 4.0, "ativo": True,
            },
        ]
    )
    resultado = analisar_skus(vendas, estoque, fornecedores, hoje=HOJE)

    soma_manual_imobilizado = resultado.resumo["valor_em_estoque_reais"].sum()
    soma_manual_excesso = resultado.resumo["valor_em_excesso_reais"].sum()
    assert resultado.financeiro["capital_total_imobilizado_reais"] == pytest.approx(soma_manual_imobilizado)
    assert resultado.financeiro["capital_em_excesso_reais"] == pytest.approx(soma_manual_excesso)
    # ambos SKUs sem venda recente e com estoque -> ambos em excesso -> os dois totais coincidem
    assert resultado.financeiro["capital_em_excesso_reais"] == pytest.approx(1200.0)  # 100*10 + 50*4


# ---------------------------------------------------------------------------
# Fase 2, item 1.1: reconstruir_estoque_retroativo (extraída de backtest.py,
# agora também usada por forecast.py para censura de ruptura)
# ---------------------------------------------------------------------------
def test_reconstruir_estoque_retroativo_ancora_no_ultimo_dia():
    dias = pd.date_range("2026-10-01", periods=5, freq="D")
    vendas_diarias = pd.Series([10.0, 10.0, 10.0, 10.0, 10.0], index=dias)

    estoque = reconstruir_estoque_retroativo(vendas_diarias, estoque_atual=0.0)

    # último dia (âncora) = estoque_atual exatamente
    assert estoque.iloc[-1] == 0.0
    # dias anteriores somam de volta as vendas futuras: 10, 20, 30, 40
    assert list(estoque.iloc[:-1]) == [40.0, 30.0, 20.0, 10.0]


def test_reconstruir_estoque_retroativo_nunca_fica_abaixo_do_estoque_atual_quando_positivo():
    dias = pd.date_range("2026-10-01", periods=10, freq="D")
    vendas_diarias = pd.Series([5.0] * 10, index=dias)
    estoque = reconstruir_estoque_retroativo(vendas_diarias, estoque_atual=50.0)
    assert (estoque >= 50.0).all()


def test_reconstruir_estoque_retroativo_serie_vazia_nao_quebra():
    vazio = pd.Series([], dtype="float64")
    resultado = reconstruir_estoque_retroativo(vazio, estoque_atual=10.0)
    assert resultado.empty
