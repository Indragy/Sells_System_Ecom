"""
Testes para src/ai_report.py: o parser da decisão de chat (marcadores
GERAR_DOCUMENTOS / CONSULTAR_HISTORICO / REPLY) e a renderização
determinística (Python, nunca a IA) da resposta de consulta ao histórico por
período.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from ai_report import (  # noqa: E402
    _construir_doc_backtest,
    _construir_doc_compras,
    _detectar_periodo_mock,
    _executar_ferramenta_chat,
    _formatar_percentual,
    _frase_fatores_previsao,
    _justificativa,
    _motivo_confianca_baixa,
    _parsear_decisao_chat,
    _previsao_com_confianca,
    _resposta_mock,
    _secao_saude_financeira,
    aplicar_promocao_planejada,
    aplicar_reforco_evento,
    aplicar_teto_orcamento,
    construir_resposta_historico,
    detectar_teto_orcamento_percentual,
    montar_payload_backtest,
)


# ---------------------------------------------------------------------------
# _parsear_decisao_chat
# ---------------------------------------------------------------------------
def test_parsear_decisao_reconhece_os_3_marcadores():
    texto = (
        "===GERAR_DOCUMENTOS===\nnao\n\n"
        "===CONSULTAR_HISTORICO===\nmes_anterior\n\n"
        "===REPLY===\nDeixa eu ver o histórico desse período..."
    )
    gerar, periodo, resposta = _parsear_decisao_chat(texto)

    assert gerar is False
    assert periodo == "mes_anterior"
    assert resposta == "Deixa eu ver o histórico desse período..."


def test_parsear_decisao_periodo_inventado_pelo_modelo_vira_none():
    # Regressão: um nome de período que o modelo alucinou (não existe em
    # PERIODOS_NOMEADOS) nunca deve ser repassado adiante para tentar buscar
    # no histórico — isso quebraria a consulta. Deve virar None (= "nenhum").
    texto = (
        "===GERAR_DOCUMENTOS===\nnao\n\n"
        "===CONSULTAR_HISTORICO===\nultimo_bimestre_fiscal\n\n"
        "===REPLY===\nVou verificar."
    )
    _, periodo, _ = _parsear_decisao_chat(texto)
    assert periodo is None


def test_parsear_decisao_sem_consulta_historico_retorna_none():
    texto = "===GERAR_DOCUMENTOS===\nsim\n\n===CONSULTAR_HISTORICO===\nnenhum\n\n===REPLY===\nAnalisando tudo."
    gerar, periodo, resposta = _parsear_decisao_chat(texto)
    assert gerar is True
    assert periodo is None
    assert resposta == "Analisando tudo."


def test_parsear_decisao_sem_marcadores_trata_tudo_como_reply():
    texto = "Olá! Em que posso ajudar?"
    gerar, periodo, resposta = _parsear_decisao_chat(texto)
    assert gerar is False
    assert periodo is None
    assert resposta == texto


@pytest.mark.parametrize("texto", ["", "   ", "\n\n"])
def test_parsear_decisao_sem_marcadores_e_sem_texto_nunca_fica_vazio(texto):
    # Bug real em produção: a IA ocasionalmente devolve zero texto (sem
    # relação com a pergunta do usuário) e, sem os marcadores de sempre,
    # isso virava uma bolha de chat completamente vazia no front-end — o
    # usuário via "nada" em vez de qualquer explicação.
    gerar, periodo, resposta = _parsear_decisao_chat(texto)
    assert gerar is False
    assert periodo is None
    assert resposta.strip() != ""


# ---------------------------------------------------------------------------
# construir_resposta_historico (texto determinístico, nunca a IA)
# ---------------------------------------------------------------------------
def test_construir_resposta_historico_com_dados():
    periodo_dados = {
        "periodo": "mes_anterior",
        "inicio": "2026-08-01",
        "fim": "2026-08-31",
        "n_pedidos_total": 42,
        "n_pedidos_validos": 39,
        "faturamento_total": 18500.0,
        "unidades_total": 210.0,
        "ticket_medio": 474.36,
        "taxa_cancelamento_percentual": 7.14,
        "por_canal": {
            "Mercado Livre": {"faturamento": 12000.0, "unidades": 140.0, "pedidos": 25},
            "Shopee": {"faturamento": 6500.0, "unidades": 70.0, "pedidos": 14},
        },
        "por_categoria": {},
        "por_sku": {},
    }

    texto = construir_resposta_historico(periodo_dados)

    assert "no mês passado" in texto
    assert "2026-08-01" in texto and "2026-08-31" in texto
    assert "R$ 18.500,00" in texto
    assert "39 pedido(s)" in texto
    assert "210 unidade(s)" in texto
    assert "R$ 474,36" in texto  # ticket médio
    assert "7.1%" in texto  # taxa de cancelamento (percentuais usam ponto, igual ao resto do projeto)
    assert "Mercado Livre: R$ 12.000,00" in texto
    assert "Shopee: R$ 6.500,00" in texto


def test_construir_resposta_historico_sem_nenhum_pedido():
    periodo_dados = {
        "periodo": "ano_anterior",
        "inicio": "2025-01-01",
        "fim": "2025-12-31",
        "n_pedidos_total": 0,
        "n_pedidos_validos": 0,
        "faturamento_total": 0.0,
        "unidades_total": 0.0,
        "ticket_medio": None,
        "taxa_cancelamento_percentual": None,
        "por_canal": {},
        "por_categoria": {},
        "por_sku": {},
    }

    texto = construir_resposta_historico(periodo_dados)

    assert "Não encontrei nenhum pedido" in texto
    assert "no ano passado" in texto


# ---------------------------------------------------------------------------
# Detecção de período por palavra-chave (modo mock)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "mensagem,periodo_esperado",
    [
        ("qual foi o faturamento do mês passado?", "mes_anterior"),
        ("como foi o último trimestre?", "trimestre_anterior"),
        ("quero saber sobre essa semana", "semana_atual"),
        ("e o ano passado, como ficou?", "ano_anterior"),
        ("me dá os últimos 90 dias", "ultimos_90_dias"),
    ],
)
def test_detectar_periodo_mock_reconhece_frases_comuns(mensagem, periodo_esperado):
    assert _detectar_periodo_mock(mensagem) == periodo_esperado


def test_detectar_periodo_mock_sem_mencao_de_periodo_retorna_none():
    assert _detectar_periodo_mock("quais SKUs estão em risco crítico?") is None


def test_resposta_mock_com_pergunta_de_periodo_sinaliza_o_periodo_sem_gerar_documentos():
    reply, documentos, periodo = _resposta_mock("qual foi o faturamento do mês passado?", payload=None, arquivos_novos=False)
    assert periodo == "mes_anterior"
    assert documentos == {}
    assert "histórico" in reply.lower()


# ---------------------------------------------------------------------------
# Teto de orçamento ("no máximo 45% do faturamento")
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "mensagem,esperado",
    [
        ("a compra deve afetar NO MÁXIMO 45% do meu faturamento", 45.0),
        ("quero um teto de 30% pro plano de compras", 30.0),
        ("não pode passar de 20,5% do faturamento", 20.5),
        ("o limite é até 100%", 100.0),
        # Bug real de produção: estas duas frases (ditas por um usuário de
        # verdade, em mensagens separadas) nunca batiam porque a regex só
        # reconhecia "não pode passar de" — faltando a palavra "pode" já
        # não disparava, mesmo sendo a forma mais natural de dizer isso.
        ("quero que o desembolso mensal, não passe de 30%", 30.0),
        ("Eu pedi para o desembolso não passar de 30%", 30.0),
        ("o gasto não deve exceder 25% do faturamento", 25.0),
        ("isso não pode superar 40% do total", 40.0),
    ],
)
def test_detectar_teto_orcamento_reconhece_frases_com_palavra_gatilho(mensagem, esperado):
    assert detectar_teto_orcamento_percentual(mensagem) == pytest.approx(esperado)


def test_detectar_teto_orcamento_sem_palavra_gatilho_retorna_none():
    # Tem "%" na frase, mas nenhuma palavra de limite/teto — não é uma instrução
    # de orçamento, é só uma menção solta a percentual (ex.: desconto).
    assert detectar_teto_orcamento_percentual("esse fornecedor dá 20% de desconto à vista") is None


def test_detectar_teto_orcamento_sem_percentual_retorna_none():
    assert detectar_teto_orcamento_percentual("quero um teto pro meu orçamento") is None


def test_detectar_teto_orcamento_palavra_gatilho_longe_do_percentual_retorna_none():
    # Bug real: "limite" aparece na mensagem, e "20%" também — mas sem
    # relação nenhuma entre si (limite de peso vs. desconto). Isso não pode
    # disparar um corte de orçamento de 20% que o usuário nunca pediu.
    mensagem = (
        "Qual o limite de peso que o fornecedor aceita? "
        "Hoje vendi com 20% de desconto à vista."
    )
    assert detectar_teto_orcamento_percentual(mensagem) is None


def test_detectar_teto_orcamento_percentual_com_casas_decimais_preservado():
    valor = detectar_teto_orcamento_percentual("não pode passar de 20,5% do faturamento")
    assert valor == pytest.approx(20.5)


@pytest.mark.parametrize(
    "valor,esperado",
    [(45.0, "45"), (20.5, "20,5"), (100.0, "100"), (33.333, "33,33")],
)
def test_formatar_percentual_mesmo_arredondamento_do_painel(valor, esperado):
    # O painel (public/index.html, função number()) usa Intl.NumberFormat
    # pt-BR com até 2 casas decimais, sem zero à direita — o documento
    # precisa formatar o teto de orçamento exatamente do mesmo jeito, senão
    # os dois lugares mostram números diferentes pro mesmo valor pedido.
    assert _formatar_percentual(valor) == esperado


def test_secao_saude_financeira_mostra_teto_com_casas_decimais_consistentes():
    financeiro = {
        "classificacao_saude_compra": "saudavel",
        "percentual_faturamento_comprometido": 11.0,
        "faturamento_total_periodo": 1300.0,
        "faturamento_projetado_horizonte": 2600.0,
        "custo_total_compras_sugeridas": 900.0,
        "custo_mensalizado_compras_sugeridas": 286.71,
        "saldo_projetado_apos_compras": 2313.29,
        "teto_orcamento_percentual": 20.5,
        "percentual_faturamento_comprometido_antes_do_teto": 47.8,
        "n_skus_adiados_por_orcamento": 1,
        "valor_adiado_por_orcamento": 3000.0,
    }
    texto = "\n".join(_secao_saude_financeira(financeiro))
    assert "20,5%" in texto
    assert "20%" not in texto.replace("20,5%", "")


def _payload_financeiro(faturamento_projetado, custo_mensalizado, custo_bruto=None):
    return {
        "financeiro": {
            "faturamento_projetado_horizonte": faturamento_projetado,
            "custo_total_compras_sugeridas": custo_bruto if custo_bruto is not None else custo_mensalizado,
            "custo_mensalizado_compras_sugeridas": custo_mensalizado,
            "percentual_faturamento_comprometido": (
                custo_mensalizado / faturamento_projetado * 100 if faturamento_projetado else None
            ),
            "classificacao_saude_compra": "atencao",
        },
        "skus": [
            {"sku": "SKU_CRITICO", "produto": "P1", "urgencia": "Crítico",
             "quantidade_sugerida": 10, "custo_estimado_compra": 6000.0, "custo_mensalizado_compra": 6000.0},
            {"sku": "SKU_ATENCAO", "produto": "P2", "urgencia": "Atenção",
             "quantidade_sugerida": 5, "custo_estimado_compra": 3000.0, "custo_mensalizado_compra": 3000.0},
            {"sku": "SKU_OK", "produto": "P3", "urgencia": "OK",
             "quantidade_sugerida": 0, "custo_estimado_compra": 0.0, "custo_mensalizado_compra": 0.0},
        ],
    }


def test_aplicar_teto_orcamento_corta_skus_menos_urgentes_ate_caber():
    # Faturamento projetado 10.000; sem teto o plano custa 9.000 (90%).
    payload = _payload_financeiro(faturamento_projetado=10000.0, custo_mensalizado=9000.0)
    ajustado = aplicar_teto_orcamento(payload, teto_percentual=50.0)  # teto = 5.000

    criticos = next(s for s in ajustado["skus"] if s["sku"] == "SKU_CRITICO")
    atencao = next(s for s in ajustado["skus"] if s["sku"] == "SKU_ATENCAO")
    ok = next(s for s in ajustado["skus"] if s["sku"] == "SKU_OK")

    # SKU_CRITICO (6.000) sozinho já passa do teto de 5.000 -> fica de fora,
    # mas a necessidade real nunca desaparece.
    assert criticos["dentro_do_orcamento"] is False
    assert criticos["quantidade_sugerida"] == 0
    assert criticos["quantidade_necessaria_original"] == 10
    assert criticos["custo_necessario_original"] == pytest.approx(6000.0)

    assert atencao["dentro_do_orcamento"] is False
    assert ok["dentro_do_orcamento"] is True  # não precisa de compra, não é afetado

    financeiro = ajustado["financeiro"]
    assert financeiro["custo_mensalizado_compras_sugeridas"] == pytest.approx(0.0)
    assert financeiro["percentual_faturamento_comprometido"] == pytest.approx(0.0)
    assert financeiro["percentual_faturamento_comprometido_antes_do_teto"] == pytest.approx(90.0)
    assert financeiro["n_skus_adiados_por_orcamento"] == 2
    assert financeiro["valor_adiado_por_orcamento"] == pytest.approx(9000.0)
    assert financeiro["classificacao_saude_compra"] == "saudavel"


def test_aplicar_teto_orcamento_nunca_corta_pela_metade_um_sku():
    # Teto de 7.000: SKU_CRITICO (6.000) cabe inteiro; SKU_ATENCAO (3.000) não
    # cabe mais (6.000 + 3.000 = 9.000 > 7.000) -> fica de fora por inteiro,
    # nunca comprando só uma fração dele.
    payload = _payload_financeiro(faturamento_projetado=10000.0, custo_mensalizado=9000.0)
    ajustado = aplicar_teto_orcamento(payload, teto_percentual=70.0)

    criticos = next(s for s in ajustado["skus"] if s["sku"] == "SKU_CRITICO")
    atencao = next(s for s in ajustado["skus"] if s["sku"] == "SKU_ATENCAO")

    assert criticos["dentro_do_orcamento"] is True
    assert criticos["quantidade_sugerida"] == 10  # inteiro, não reduzido
    assert atencao["dentro_do_orcamento"] is False
    assert atencao["quantidade_sugerida"] == 0  # fora por inteiro, não pela metade


def test_aplicar_teto_orcamento_quando_ja_cabe_nao_corta_nada():
    # Teto de 90% (9.000) cabe exatamente o plano inteiro (6.000 + 3.000) — nada
    # deve ser cortado.
    payload = _payload_financeiro(faturamento_projetado=10000.0, custo_mensalizado=9000.0)
    ajustado = aplicar_teto_orcamento(payload, teto_percentual=90.0)

    assert ajustado["financeiro"]["n_skus_adiados_por_orcamento"] == 0
    for sku in ajustado["skus"]:
        assert sku["dentro_do_orcamento"] is True


def test_aplicar_teto_orcamento_sem_faturamento_projetado_avisa_e_nao_altera_plano():
    payload = _payload_financeiro(faturamento_projetado=0.0, custo_mensalizado=0.0)
    ajustado = aplicar_teto_orcamento(payload, teto_percentual=45.0)

    assert "teto_orcamento_aviso" in ajustado["financeiro"]
    assert ajustado["skus"] == payload["skus"]  # nada foi tocado


def test_aplicar_teto_orcamento_e_idempotente_ao_reaplicar_com_teto_maior():
    # Bug real: pedir um teto, depois pedir um teto MAIOR na mesma conversa
    # (sem reenviar planilhas — o payload volta já ajustado da rodada
    # anterior) tinha que devolver os SKUs adiados pro plano, não deixá-los
    # travados em quantidade zero para sempre.
    payload = _payload_financeiro(faturamento_projetado=10000.0, custo_mensalizado=9000.0)
    primeira_rodada = aplicar_teto_orcamento(payload, teto_percentual=50.0)
    atencao_primeira = next(s for s in primeira_rodada["skus"] if s["sku"] == "SKU_ATENCAO")
    assert atencao_primeira["dentro_do_orcamento"] is False
    assert atencao_primeira["quantidade_sugerida"] == 0

    segunda_rodada = aplicar_teto_orcamento(primeira_rodada, teto_percentual=90.0)
    criticos = next(s for s in segunda_rodada["skus"] if s["sku"] == "SKU_CRITICO")
    atencao = next(s for s in segunda_rodada["skus"] if s["sku"] == "SKU_ATENCAO")

    assert criticos["dentro_do_orcamento"] is True
    assert criticos["quantidade_sugerida"] == 10
    # SKU_ATENCAO precisa voltar ao plano com o teto maior — não pode ficar
    # "preso" em quantidade zero só porque uma rodada anterior o cortou.
    assert atencao["dentro_do_orcamento"] is True
    assert atencao["quantidade_sugerida"] == 5
    assert segunda_rodada["financeiro"]["n_skus_adiados_por_orcamento"] == 0
    # Os totais "antes do teto" precisam refletir a necessidade REAL (9.000),
    # não o que sobrou da rodada anterior (6.000, só o SKU_CRITICO).
    assert segunda_rodada["financeiro"]["custo_mensalizado_compras_sugeridas_antes_do_teto"] == pytest.approx(9000.0)


def test_aplicar_teto_orcamento_reaplicar_com_teto_menor_continua_cortando():
    payload = _payload_financeiro(faturamento_projetado=10000.0, custo_mensalizado=9000.0)
    primeira_rodada = aplicar_teto_orcamento(payload, teto_percentual=90.0)
    segunda_rodada = aplicar_teto_orcamento(primeira_rodada, teto_percentual=50.0)

    atencao = next(s for s in segunda_rodada["skus"] if s["sku"] == "SKU_ATENCAO")
    assert atencao["dentro_do_orcamento"] is False
    assert atencao["quantidade_necessaria_original"] == 5
    assert atencao["custo_necessario_original"] == pytest.approx(3000.0)


# ---------------------------------------------------------------------------
# _construir_doc_compras — seção "Linhas Rejeitadas na Importação" (Fase 1,
# itens 3+4: validação linha a linha em vez de tudo-ou-nada)
# ---------------------------------------------------------------------------
def _payload_minimo_para_documento(linhas_rejeitadas=None):
    return {
        "data_referencia": "2026-09-01",
        "skus": [],
        "financeiro": {},
        "linhas_rejeitadas": linhas_rejeitadas or [],
    }


def test_documento_sem_linhas_rejeitadas_nao_mostra_a_secao():
    doc = _construir_doc_compras(_payload_minimo_para_documento())
    assert "Linhas Rejeitadas" not in doc


def test_documento_com_linhas_rejeitadas_lista_planilha_linha_e_motivo():
    rejeicoes = [
        {"planilha": "vendas.csv", "linha": 3, "motivo": "canal desconhecido: 'Magalu'"},
        {"planilha": "estoque.csv", "linha": 5, "motivo": "SKU duplicado, linha ignorada: 'SKU001'"},
    ]
    doc = _construir_doc_compras(_payload_minimo_para_documento(rejeicoes))

    assert "Linhas Rejeitadas na Importação" in doc
    assert "vendas.csv" in doc and "| 3 |" in doc and "canal desconhecido" in doc
    assert "estoque.csv" in doc and "| 5 |" in doc and "SKU duplicado" in doc


# ---------------------------------------------------------------------------
# _construir_doc_compras — seção "Capital Parado (Excesso de Estoque)"
# (Fase 1, item 6)
# ---------------------------------------------------------------------------
def test_documento_sem_skus_em_excesso_nao_mostra_a_secao_de_capital_parado():
    payload = _payload_minimo_para_documento()
    payload["skus"] = [
        {
            "sku": "SKU_OK", "produto": "P", "urgencia": "OK", "quantidade_sugerida": 0,
            "custo_estimado_compra": 0.0, "estoque_atual": 10, "valor_em_excesso_reais": 0.0,
        }
    ]
    doc = _construir_doc_compras(payload)
    assert "Capital Parado" not in doc


def test_documento_com_sku_em_excesso_lista_capital_parado_ordenado_por_valor():
    payload = _payload_minimo_para_documento()
    payload["skus"] = [
        {
            "sku": "SKU_POUCO", "produto": "Pouco Parado", "urgencia": "Excesso", "quantidade_sugerida": 0,
            "custo_estimado_compra": 0.0, "estoque_atual": 10, "valor_em_excesso_reais": 100.0,
        },
        {
            "sku": "SKU_MUITO", "produto": "Muito Parado", "urgencia": "Excesso", "quantidade_sugerida": 0,
            "custo_estimado_compra": 0.0, "estoque_atual": 500, "valor_em_excesso_reais": 9000.0,
        },
    ]
    doc = _construir_doc_compras(payload)

    assert "Capital Parado (Excesso de Estoque)" in doc
    pos_muito = doc.index("SKU_MUITO")
    pos_pouco = doc.index("SKU_POUCO")
    assert pos_muito < pos_pouco  # maior valor parado aparece primeiro


# ---------------------------------------------------------------------------
# montar_payload_backtest / _construir_doc_backtest (Fase 1, item 7)
# ---------------------------------------------------------------------------
def test_montar_payload_backtest_e_construir_doc_backtest_ponta_a_ponta():
    from backtest import executar_backtest

    hoje = pd.Timestamp("2026-10-11")
    vendas = pd.DataFrame(
        {
            "data": pd.date_range("2026-09-01", periods=40, freq="D"),
            "sku": "SKU_X",
            "canal": "Mercado Livre",
            "quantidade": 10,
            "preco_unitario": 50.0,
        }
    )
    estoque = pd.DataFrame(
        [{"sku": "SKU_X", "produto": "Produto X", "estoque_atual": 0, "estoque_minimo": 0, "deposito": "Central"}]
    )
    fornecedores = pd.DataFrame(
        [
            {
                "sku": "SKU_X", "fornecedor": "F1", "lead_time_dias": 2, "lead_time_maximo_dias": 2,
                "quantidade_minima_pedido": 1, "custo_unitario": 30.0, "ativo": True,
            }
        ]
    )

    resultado = executar_backtest(vendas, estoque, fornecedores, hoje=hoje, janela_dias=5)
    payload = montar_payload_backtest(resultado, hoje)

    assert payload["janela_dias"] == 5
    assert payload["r_evitado_ruptura_reais"] == pytest.approx(200.0)
    assert len(payload["por_sku"]) == 1
    assert payload["premissas"]  # nunca vazio

    doc = _construir_doc_backtest(payload)
    assert "Backtest" in doc
    assert "SKU_X" in doc
    assert "Premissas desta Estimativa" in doc
    for premissa in payload["premissas"]:
        assert premissa in doc


def test_construir_doc_backtest_sem_nenhum_sku_nao_quebra():
    payload = {
        "data_referencia": "2026-10-11",
        "janela_dias": 90,
        "r_evitado_ruptura_reais": 0.0,
        "r_evitado_excesso_reais": 0.0,
        "dias_ruptura_evitados_total": 0,
        "premissas": ["premissa 1"],
        "por_sku": [],
    }
    doc = _construir_doc_backtest(payload)
    assert "Nenhum SKU teria evitado ruptura" in doc
    assert "Nenhum SKU com capital em excesso evitável" in doc


# ---------------------------------------------------------------------------
# Previsão de demanda (Fase 2): justificativa cita os fatores, coluna de
# confiança no documento, e a ferramenta de chat `informar_promocao_planejada`
# ---------------------------------------------------------------------------
def test_frase_fatores_previsao_cita_numeros_reais_dos_fatores_aplicados():
    sku = {
        "fatores_previsao": {"demanda_base": 12.0, "sazonal_anual": 1.35, "promocao_lift": 0.4},
        "previsao_demanda_diaria": 22.7,
        "metodo_previsao": "robusta",
    }
    frase = _frase_fatores_previsao(sku, pd.Timestamp("2026-11-05"))
    assert "demanda base 12,0/dia" in frase
    assert "fator sazonal de novembro 1,35" in frase
    assert "promoção ativa +40%" in frase
    assert "previsão 22,7/dia" in frase


def test_frase_fatores_previsao_croston_tem_frase_propria():
    sku = {"fatores_previsao": {"demanda_base": 1.0}, "previsao_demanda_diaria": 1.0, "metodo_previsao": "croston_sba"}
    assert "Croston/SBA" in _frase_fatores_previsao(sku)


@pytest.mark.parametrize(
    "sku",
    [
        {"fatores_previsao": {}, "previsao_demanda_diaria": 10.0},
        {"fatores_previsao": {"demanda_base": 10.0}, "previsao_demanda_diaria": None},
    ],
)
def test_frase_fatores_previsao_sem_fatores_ou_previsao_devolve_none(sku):
    assert _frase_fatores_previsao(sku) is None


def test_frase_fatores_previsao_so_demanda_base_nao_cita_tendencia_neutra():
    sku = {
        "fatores_previsao": {"demanda_base": 10.0, "tendencia": 1.0, "sazonal_semanal": 1.0, "sazonal_anual": 1.0},
        "previsao_demanda_diaria": 10.0,
        "metodo_previsao": "robusta",
    }
    frase = _frase_fatores_previsao(sku)
    assert frase == "demanda base 10,0/dia, previsão 10,0/dia."


def test_justificativa_inclui_frase_de_fatores_quando_disponivel():
    sku = {
        "urgencia": "Crítico",
        "estoque_atual": 5,
        "cobertura_dias": 2.0,
        "lead_time_dias": 10,
        "fatores_previsao": {"demanda_base": 12.0},
        "previsao_demanda_diaria": 12.0,
        "metodo_previsao": "robusta",
    }
    texto = _justificativa(sku, pd.Timestamp("2026-10-20"))
    assert "risco de ruptura" in texto
    assert "demanda base 12,0/dia" in texto


def test_justificativa_sem_fatores_mantem_apenas_a_frase_base():
    sku = {"urgencia": "OK", "cobertura_dias": 40.0, "lead_time_dias": 10}
    assert _justificativa(sku) == "Sem urgência de compra no momento."


def test_previsao_com_confianca_formata_numero_e_rotulo():
    assert _previsao_com_confianca({"previsao_demanda_diaria": 22.7, "confianca_previsao": "baixa"}) == "22,7/dia (baixa)"


def test_previsao_com_confianca_sem_dado_e_nd():
    assert _previsao_com_confianca({"previsao_demanda_diaria": None, "confianca_previsao": None}) == "N/D"


def test_motivo_confianca_baixa_usa_avisos_quando_existem():
    assert _motivo_confianca_baixa({"avisos_previsao": ["sem leitura de estoque nesta chamada"]}) == (
        "sem leitura de estoque nesta chamada"
    )


def test_motivo_confianca_baixa_sem_avisos_usa_metodo():
    assert "Croston" in _motivo_confianca_baixa({"metodo_previsao": "croston_sba", "avisos_previsao": []})


def test_construir_doc_compras_mostra_previsao_e_secao_confianca_baixa():
    payload = {
        "data_referencia": "2026-10-20",
        "financeiro": {},
        "skus": [
            {
                "sku": "SKU_BAIXA", "produto": "Produto Baixa", "urgencia": "Crítico",
                "quantidade_sugerida": 10, "fornecedor_recomendado": "F1",
                "custo_estimado_compra": 100.0, "estoque_atual": 0,
                "cobertura_dias": 0.0, "lead_time_dias": 5,
                "previsao_demanda_diaria": 3.0, "confianca_previsao": "baixa",
                "metodo_previsao": "croston_sba", "fatores_previsao": {"demanda_base": 3.0},
                "avisos_previsao": ["histórico curto"],
            },
        ],
    }
    doc = _construir_doc_compras(payload)
    assert "Previsão (confiança)" in doc
    assert "3,0/dia (baixa)" in doc
    assert "## Previsão de Demanda — Atenção" in doc
    assert "histórico curto" in doc


def test_construir_doc_compras_sem_sku_de_confianca_baixa_nao_mostra_secao():
    payload = {
        "data_referencia": "2026-10-20",
        "financeiro": {},
        "skus": [
            {
                "sku": "SKU_ALTA", "produto": "Produto Alta", "urgencia": "OK",
                "quantidade_sugerida": 0, "fornecedor_recomendado": "F1",
                "custo_estimado_compra": 0.0, "estoque_atual": 50,
                "cobertura_dias": 50.0, "lead_time_dias": 5,
                "previsao_demanda_diaria": 1.0, "confianca_previsao": "alta",
                "metodo_previsao": "robusta", "fatores_previsao": {"demanda_base": 1.0},
                "avisos_previsao": [],
            },
        ],
    }
    assert "## Previsão de Demanda — Atenção" not in _construir_doc_compras(payload)


def _payload_promocao() -> dict:
    return {
        "data_referencia": "2026-10-20",
        "financeiro": {
            "faturamento_projetado_horizonte": 10000.0,
            "custo_total_compras_sugeridas": 0.0,
            "custo_mensalizado_compras_sugeridas": 0.0,
            "percentual_faturamento_comprometido": 0.0,
            "classificacao_saude_compra": "saudavel",
            "capital_em_excesso_reais": 0.0,
        },
        "skus": [
            {
                "sku": "SKU_X", "produto": "Produto X", "categoria": "Eletrônicos",
                "estoque_atual": 0, "estoque_minimo": 10,
                "lead_time_dias": 5, "custo_unitario": 20.0, "fornecedor_recomendado": "Fornecedor X",
                "quantidade_minima_pedido": 1,
                "velocidade_referencia": 10.0,
                "previsao_demanda_diaria": 10.0,
                "confianca_previsao": "alta", "metodo_previsao": "robusta",
                "fatores_previsao": {"demanda_base": 10.0},
                "avisos_previsao": [],
                "lift_promocao_disponivel": 0.5,
                "promocao_planejada_ativa": False,
                "urgencia": "Crítico",
                "valor_em_estoque_reais": 0.0,
                "valor_em_excesso_reais": 0.0,
            },
            {
                "sku": "SKU_Y", "produto": "Produto Y", "categoria": "Eletrônicos",
                "estoque_atual": 50, "estoque_minimo": 2,
                "lead_time_dias": 5, "custo_unitario": 10.0, "fornecedor_recomendado": "Fornecedor Y",
                "quantidade_minima_pedido": 1,
                "velocidade_referencia": 5.0,
                "previsao_demanda_diaria": 5.0,
                "confianca_previsao": "alta", "metodo_previsao": "robusta",
                "fatores_previsao": {"demanda_base": 5.0},
                "avisos_previsao": [],
                "lift_promocao_disponivel": 0.2,
                "promocao_planejada_ativa": False,
                "urgencia": "OK",
                "valor_em_estoque_reais": 500.0,
                "valor_em_excesso_reais": 0.0,
            },
            {
                "sku": "SKU_SEM_DADO", "produto": "Produto Z", "categoria": "Casa",
                "estoque_atual": 20, "estoque_minimo": 1,
                "lead_time_dias": 3, "custo_unitario": 5.0,
                "quantidade_minima_pedido": 1,
                "velocidade_referencia": 2.0,
                "previsao_demanda_diaria": 2.0,
                "confianca_previsao": "media", "metodo_previsao": "robusta",
                "fatores_previsao": {"demanda_base": 2.0},
                "avisos_previsao": [],
                "lift_promocao_disponivel": None,
                "promocao_planejada_ativa": False,
                "urgencia": "OK",
                "valor_em_estoque_reais": 100.0,
                "valor_em_excesso_reais": 0.0,
            },
        ],
    }


def test_aplicar_promocao_planejada_ativa_recalcula_campos_dependentes():
    payload = aplicar_promocao_planejada(_payload_promocao(), "SKU_X", ativar=True)[0]

    sku = next(s for s in payload["skus"] if s["sku"] == "SKU_X")
    assert sku["velocidade_referencia"] == pytest.approx(15.0)
    assert sku["previsao_demanda_diaria"] == pytest.approx(15.0)
    assert sku["fatores_previsao"]["promocao_lift"] == pytest.approx(0.5)
    assert sku["promocao_planejada_ativa"] is True
    # necessidade_bruta = 15*30 + 10 - 0 = 460
    assert sku["quantidade_sugerida"] == 460
    assert sku["custo_estimado_compra"] == pytest.approx(9200.0)

    sku_y = next(s for s in payload["skus"] if s["sku"] == "SKU_Y")
    assert sku_y["velocidade_referencia"] == pytest.approx(5.0)  # não afetado


def test_aplicar_promocao_planejada_mensagem_cita_o_sku_ativado():
    _, mensagem = aplicar_promocao_planejada(_payload_promocao(), "SKU_X", ativar=True)
    assert "ativada" in mensagem
    assert "SKU_X" in mensagem


def test_aplicar_promocao_planejada_e_idempotente_ao_ativar_duas_vezes():
    payload, _ = aplicar_promocao_planejada(_payload_promocao(), "SKU_X", ativar=True)
    payload, mensagem = aplicar_promocao_planejada(payload, "SKU_X", ativar=True)
    sku = next(s for s in payload["skus"] if s["sku"] == "SKU_X")
    assert sku["previsao_demanda_diaria"] == pytest.approx(15.0)  # não dobrou
    assert "Nenhuma mudança" in mensagem


def test_aplicar_promocao_planejada_desativar_reverte_para_previsao_original():
    payload, _ = aplicar_promocao_planejada(_payload_promocao(), "SKU_X", ativar=True)
    payload, mensagem = aplicar_promocao_planejada(payload, "SKU_X", ativar=False)

    sku = next(s for s in payload["skus"] if s["sku"] == "SKU_X")
    assert sku["previsao_demanda_diaria"] == pytest.approx(10.0)
    assert sku["promocao_planejada_ativa"] is False
    assert "promocao_lift" not in sku["fatores_previsao"]
    assert "desativada" in mensagem


def test_aplicar_promocao_planejada_sem_dado_avisa_e_nao_altera():
    payload, mensagem = aplicar_promocao_planejada(_payload_promocao(), "SKU_SEM_DADO", ativar=True)
    sku = next(s for s in payload["skus"] if s["sku"] == "SKU_SEM_DADO")
    assert sku["previsao_demanda_diaria"] == pytest.approx(2.0)
    assert sku["promocao_planejada_ativa"] is False
    assert "Sem dado histórico suficiente" in mensagem
    assert "SKU_SEM_DADO" in mensagem


def test_aplicar_promocao_planejada_sku_ou_categoria_nao_encontrado():
    _, mensagem = aplicar_promocao_planejada(_payload_promocao(), "SKU_INEXISTENTE", ativar=True)
    assert "Não encontrei" in mensagem


def test_aplicar_promocao_planejada_por_categoria_afeta_todos_os_skus_da_categoria():
    payload, mensagem = aplicar_promocao_planejada(_payload_promocao(), "Eletrônicos", ativar=True)
    sku_x = next(s for s in payload["skus"] if s["sku"] == "SKU_X")
    sku_y = next(s for s in payload["skus"] if s["sku"] == "SKU_Y")
    assert sku_x["promocao_planejada_ativa"] is True
    assert sku_y["promocao_planejada_ativa"] is True
    assert "SKU_X" in mensagem and "SKU_Y" in mensagem


def test_aplicar_promocao_planejada_atualiza_totais_financeiros():
    payload, _ = aplicar_promocao_planejada(_payload_promocao(), "SKU_X", ativar=True)
    assert payload["financeiro"]["custo_total_compras_sugeridas"] == pytest.approx(9200.0)


def test_executar_ferramenta_chat_informar_promocao_planejada_sem_payload():
    texto, payload = _executar_ferramenta_chat(
        "informar_promocao_planejada", {"sku_ou_categoria": "SKU_X", "ativar": True}, None
    )
    assert payload is None
    assert "Não há plano de compras" in texto


def test_executar_ferramenta_chat_informar_promocao_planejada_aplica_e_retorna_payload():
    texto, payload_atualizado = _executar_ferramenta_chat(
        "informar_promocao_planejada", {"sku_ou_categoria": "SKU_X", "ativar": True}, _payload_promocao()
    )
    sku = next(s for s in payload_atualizado["skus"] if s["sku"] == "SKU_X")
    assert sku["promocao_planejada_ativa"] is True
    assert "ativada" in texto


# --- Regressão (07/11/2026): produto sem venda derrubava o chat -------------------------------
# Sem venda não há data de ruptura (NaT). O NaT chegava ao json.dumps do
# pacote enviado à IA, a montagem quebrava ANTES de chamar a IA, e o usuário
# via "A inteligência artificial não respondeu agora" — com qualquer planilha
# real que tivesse um produto parado.
def test_payload_com_produto_sem_venda_vira_json_e_chega_a_ia(monkeypatch):
    import io
    import json
    import types

    import anthropic

    import ai_report
    from analysis import analisar_skus
    from ingest import carregar_dados

    raiz = Path(__file__).resolve().parent.parent / "data"
    # Dados de exemplo + um produto que NUNCA vendeu (sem data de ruptura).
    estoque = (raiz / "estoque.csv").read_text(encoding="utf-8").rstrip("\n") + "\nPARADO1,Produto sem venda,40,0,Central\n"
    fornecedores = (raiz / "fornecedores.csv").read_text(encoding="utf-8").rstrip("\n")
    colunas = fornecedores.splitlines()[0].split(",")
    valores = {"sku": "PARADO1", "fornecedor": "Fornecedor Alfa", "lead_time_dias": "15",
               "quantidade_minima_pedido": "10", "custo_unitario": "5.0", "ativo": "True"}
    fornecedores += "\n" + ",".join(valores.get(c, "") for c in colunas) + "\n"
    assert estoque.splitlines()[0].startswith("sku,produto,estoque_atual"), "cabeçalho do estoque de exemplo mudou"
    dados = carregar_dados(
        raiz / "vendas.csv", io.BytesIO(estoque.encode()), io.BytesIO(fornecedores.encode())
    )
    resultado = analisar_skus(dados.vendas, dados.estoque, dados.fornecedores)
    assert resultado.resumo["data_estimada_ruptura"].isna().any(), "precisa haver SKU sem venda"

    payload = ai_report.montar_payload(resultado, dados.vendas["data"].max() + pd.Timedelta(days=1))
    json.dumps(payload)  # não pode levantar TypeError (NaT)
    sem_venda = [s for s in payload["skus"] if s["data_estimada_ruptura"] is None]
    assert sem_venda, "SKU sem venda deve ir com data_estimada_ruptura = None"

    enviados = []

    class _Mensagens:
        def create(self, **kw):
            enviados.append(kw)
            bloco = types.SimpleNamespace(type="text", text='{"gerar_documentos": false, "resposta": "ok"}')
            return types.SimpleNamespace(content=[bloco], stop_reason="end_turn")

    class _Cliente:
        def __init__(self, **kw):
            self.messages = _Mensagens()

    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-teste")
    monkeypatch.setattr(anthropic, "Anthropic", _Cliente)
    ai_report.gerar_resposta_chat("Preciso do relatório completo", payload, arquivos_novos=True)
    assert len(enviados) == 1


def _payload_antes_da_black_friday() -> dict:
    payload = _payload_promocao()
    payload["data_referencia"] = "2026-11-10"  # horizonte 10/11-09/12 contém a Black Friday (24 a 28/11)
    return payload


def _calendario():
    from forecast import carregar_calendario_comercial

    return carregar_calendario_comercial(Path(__file__).resolve().parent.parent / "data" / "calendario_comercial.json")


def test_reforco_evento_informado_pesa_pela_fracao_do_horizonte():
    # 5 dias de Black Friday em 30 de horizonte, 3x na data: 1 + 5/30 * 2 = 1,333
    payload, mensagem = aplicar_reforco_evento(_payload_antes_da_black_friday(), "SKU_X", "black friday", 3, _calendario())
    sku = next(s for s in payload["skus"] if s["sku"] == "SKU_X")
    assert sku["velocidade_referencia"] == pytest.approx(10 * (1 + 5 / 30 * 2))
    assert sku["quantidade_sugerida"] == math.ceil(sku["velocidade_referencia"] * 30 + 10)
    assert "informado pelo lojista" in mensagem
    assert next(s for s in payload["skus"] if s["sku"] == "SKU_Y")["velocidade_referencia"] == pytest.approx(5.0)


def test_reforco_evento_reinformar_troca_e_multiplicador_1_remove():
    cal = _calendario()
    payload, _ = aplicar_reforco_evento(_payload_antes_da_black_friday(), "Eletrônicos", "Black Friday", 3, cal)
    payload, _ = aplicar_reforco_evento(payload, "Eletrônicos", "Black Friday", 2, cal)
    sku = next(s for s in payload["skus"] if s["sku"] == "SKU_X")
    assert sku["velocidade_referencia"] == pytest.approx(10 * (1 + 5 / 30))  # trocou, não somou
    payload, _ = aplicar_reforco_evento(payload, "Eletrônicos", "Black Friday", 1, cal)
    assert next(s for s in payload["skus"] if s["sku"] == "SKU_X")["velocidade_referencia"] == pytest.approx(10.0)


def test_reforco_evento_nao_soma_em_cima_do_efeito_medido_e_recusa_fora_do_horizonte():
    cal = _calendario()
    payload = _payload_antes_da_black_friday()
    payload["skus"][0]["fatores_previsao"]["evento"] = "Black Friday"
    payload, mensagem = aplicar_reforco_evento(payload, "SKU_X", "Black Friday", 3, cal)
    assert payload["skus"][0]["velocidade_referencia"] == pytest.approx(10.0)
    assert "medido no histórico" in mensagem
    _, mensagem = aplicar_reforco_evento(_payload_promocao(), "SKU_X", "Natal", 3, cal)  # 20/10: Natal fora
    assert "não cai no período" in mensagem
    _, mensagem = aplicar_reforco_evento(_payload_promocao(), "SKU_X", "Carnaval", 3, cal)
    assert "Não conheço" in mensagem


def test_promocao_escala_a_taxa_de_compra_sem_descartar_piso_teto_ou_evento():
    payload = _payload_promocao()
    payload["skus"][0]["velocidade_referencia"] = 12.0  # taxa já com piso/evento acima da previsão crua (10)
    payload, _ = aplicar_promocao_planejada(payload, "SKU_X", ativar=True)
    assert payload["skus"][0]["velocidade_referencia"] == pytest.approx(18.0)
