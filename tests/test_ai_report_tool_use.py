"""Testes do tool use de verdade em gerar_resposta_chat: a IA decide QUAL
ferramenta chamar e com QUE parâmetro (ex.: ajustar o teto de orçamento numa
forma de fala que o atalho por regex não cobriu), mas quem executa o corte é
sempre _executar_ferramenta_chat/aplicar_teto_orcamento, em Python — nunca a
IA. Usa um cliente Anthropic falso (sem rede, sem custo, determinístico).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from ai_report import _executar_ferramenta_chat, gerar_resposta_chat  # noqa: E402


def _payload_financeiro(faturamento_projetado, custo_mensalizado):
    return {
        "financeiro": {
            "faturamento_projetado_horizonte": faturamento_projetado,
            "custo_total_compras_sugeridas": custo_mensalizado,
            "custo_mensalizado_compras_sugeridas": custo_mensalizado,
            "percentual_faturamento_comprometido": (
                custo_mensalizado / faturamento_projetado * 100 if faturamento_projetado else None
            ),
            "classificacao_saude_compra": "atencao",
        },
        "skus": [
            {
                "sku": "SKU_CRITICO",
                "produto": "P1",
                "urgencia": "Crítico",
                "quantidade_sugerida": 10,
                "custo_estimado_compra": 6000.0,
                "custo_mensalizado_compra": 6000.0,
            },
            {
                "sku": "SKU_ATENCAO",
                "produto": "P2",
                "urgencia": "Atenção",
                "quantidade_sugerida": 5,
                "custo_estimado_compra": 3000.0,
                "custo_mensalizado_compra": 3000.0,
            },
        ],
    }


# ---------------------------------------------------------------------------
# _executar_ferramenta_chat (pura, sem rede)
# ---------------------------------------------------------------------------
def test_executar_ferramenta_ajustar_teto_aplica_o_corte_de_verdade():
    payload = _payload_financeiro(faturamento_projetado=10000.0, custo_mensalizado=9000.0)

    texto_resultado, payload_atualizado = _executar_ferramenta_chat(
        "ajustar_teto_orcamento", {"percentual": 50}, payload
    )

    assert payload_atualizado["financeiro"]["teto_orcamento_percentual"] == 50
    assert payload_atualizado["financeiro"]["n_skus_adiados_por_orcamento"] >= 1
    assert "n_skus_adiados_por_orcamento" in texto_resultado


def test_executar_ferramenta_sem_payload_nao_quebra():
    texto_resultado, payload_atualizado = _executar_ferramenta_chat(
        "ajustar_teto_orcamento", {"percentual": 30}, None
    )
    assert payload_atualizado is None
    assert "não há plano" in texto_resultado.lower() or "nenhuma planilha" in texto_resultado.lower()


def test_executar_ferramenta_desconhecida_nao_quebra():
    payload = _payload_financeiro(10000.0, 9000.0)
    texto_resultado, payload_atualizado = _executar_ferramenta_chat("outra_coisa", {}, payload)
    assert payload_atualizado is payload
    assert "desconhecida" in texto_resultado.lower()


# ---------------------------------------------------------------------------
# gerar_resposta_chat — loop de tool use, com cliente Anthropic falso
# ---------------------------------------------------------------------------
class _BlocoTexto:
    type = "text"

    def __init__(self, texto):
        self.text = texto


class _BlocoToolUse:
    type = "tool_use"

    def __init__(self, id_, name, input_):
        self.id = id_
        self.name = name
        self.input = input_


class _RespostaFalsa:
    def __init__(self, content, stop_reason):
        self.content = content
        self.stop_reason = stop_reason


class _MessagesFalso:
    def __init__(self, respostas):
        self._respostas = list(respostas)

    def create(self, **kwargs):
        return self._respostas.pop(0)


class _ClienteFalso:
    def __init__(self, respostas):
        self.messages = _MessagesFalso(respostas)


class _ModuloAnthropicFalso:
    def __init__(self, respostas):
        self._respostas = respostas

    def Anthropic(self, timeout=None, **_kwargs):  # assinatura igual à real (timeout=...)
        return _ClienteFalso(self._respostas)


def test_gerar_resposta_chat_chama_a_ferramenta_e_devolve_payload_atualizado(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake-key-para-teste")
    payload = _payload_financeiro(faturamento_projetado=10000.0, custo_mensalizado=9000.0)

    respostas = [
        _RespostaFalsa(
            content=[_BlocoToolUse("call_1", "ajustar_teto_orcamento", {"percentual": 30})],
            stop_reason="tool_use",
        ),
        _RespostaFalsa(
            content=[
                _BlocoTexto(
                    "===GERAR_DOCUMENTOS===\nnao\n\n"
                    "===CONSULTAR_HISTORICO===\nnenhum\n\n"
                    "===REPLY===\nAjustei o teto para 30%, como você pediu."
                )
            ],
            stop_reason="end_turn",
        ),
    ]
    monkeypatch.setitem(sys.modules, "anthropic", _ModuloAnthropicFalso(respostas))

    reply, documentos, periodo, payload_atualizado = gerar_resposta_chat(
        "corrige pra 30%, por favor", payload, arquivos_novos=False
    )

    assert "30%" in reply
    assert documentos == {}
    assert periodo is None
    assert payload_atualizado["financeiro"]["teto_orcamento_percentual"] == 30


def test_gerar_resposta_chat_sem_chamar_ferramenta_mantem_payload_original(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake-key-para-teste")
    payload = _payload_financeiro(faturamento_projetado=10000.0, custo_mensalizado=9000.0)

    respostas = [
        _RespostaFalsa(
            content=[
                _BlocoTexto(
                    "===GERAR_DOCUMENTOS===\nnao\n\n"
                    "===CONSULTAR_HISTORICO===\nnenhum\n\n"
                    "===REPLY===\nOi! Em que posso ajudar?"
                )
            ],
            stop_reason="end_turn",
        ),
    ]
    monkeypatch.setitem(sys.modules, "anthropic", _ModuloAnthropicFalso(respostas))

    reply, documentos, periodo, payload_atualizado = gerar_resposta_chat(
        "oi", payload, arquivos_novos=False
    )

    assert payload_atualizado is payload


def test_gerar_resposta_chat_para_apos_limite_de_rodadas_sem_travar(monkeypatch):
    # Modelo "teimoso" que só chama ferramenta e nunca fecha com texto —
    # não pode travar o chat nem entrar em loop infinito.
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake-key-para-teste")
    payload = _payload_financeiro(faturamento_projetado=10000.0, custo_mensalizado=9000.0)

    resposta_tool_use = _RespostaFalsa(
        content=[_BlocoToolUse("call_x", "ajustar_teto_orcamento", {"percentual": 10})],
        stop_reason="tool_use",
    )
    respostas = [resposta_tool_use] * 10  # mais do que MAX_RODADAS_TOOL_USE
    monkeypatch.setitem(sys.modules, "anthropic", _ModuloAnthropicFalso(respostas))

    reply, documentos, periodo, payload_atualizado = gerar_resposta_chat(
        "corrige", payload, arquivos_novos=False
    )

    assert isinstance(reply, str) and reply  # nunca vazio/None
    assert payload_atualizado["financeiro"]["teto_orcamento_percentual"] == 10


# ---------------------------------------------------------------------------
# _executar_ferramenta_chat — calcular_preco_venda
# ---------------------------------------------------------------------------
def test_executar_ferramenta_calcular_preco_venda_nao_precisa_de_payload():
    texto_resultado, payload_atualizado = _executar_ferramenta_chat(
        "calcular_preco_venda",
        {"custo_produto": 100, "margem_desejada_percentual": 20},
        None,  # nenhuma planilha foi analisada ainda — a ferramenta não depende disso
    )
    assert payload_atualizado is None  # não mexe no plano de compras
    assert "125" in texto_resultado  # 100 / (1 - 0.20) = 125.0


def test_executar_ferramenta_calcular_preco_venda_usa_zero_para_parametros_ausentes():
    texto_resultado, _ = _executar_ferramenta_chat(
        "calcular_preco_venda",
        {"custo_produto": 50, "margem_desejada_percentual": 10},  # só o obrigatório
        None,
    )
    assert "ErroPrecificacao" not in texto_resultado


def test_executar_ferramenta_calcular_preco_venda_percentuais_invalidos_nao_quebra():
    texto_resultado, payload_atualizado = _executar_ferramenta_chat(
        "calcular_preco_venda",
        {
            "custo_produto": 50,
            "margem_desejada_percentual": 80,
            "despesas_percentual": 20,
            "comissao_percentual": 20,
        },
        None,
    )
    assert "100" in texto_resultado or "não existe preço" in texto_resultado.lower()
    assert payload_atualizado is None
