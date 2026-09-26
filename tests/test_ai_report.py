"""
Testes para src/ai_report.py: o parser da decisão de chat (marcadores
GERAR_DOCUMENTOS / CONSULTAR_HISTORICO / REPLY) e a renderização
determinística (Python, nunca a IA) da resposta de consulta ao histórico por
período.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from ai_report import (  # noqa: E402
    _detectar_periodo_mock,
    _parsear_decisao_chat,
    _resposta_mock,
    construir_resposta_historico,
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
