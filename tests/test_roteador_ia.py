"""Item 5: roteador Haiku/Sonnet, histórico de 6 trocas + resumo, cache do prompt."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import ai_report  # noqa: E402
import roteador_ia  # noqa: E402
from config_ia import MODELO_ECONOMICO, modelo_configurado  # noqa: E402
from ia_prompts import _montar_system_chat  # noqa: E402


@pytest.fixture(autouse=True)
def _limpo(monkeypatch):
    for v in ("ALFRED_HAIKU_PLANOS", "ALFRED_ROTEADOR_IA", "ALFRED_MODELO_IA", "ANTHROPIC_MODEL"):
        monkeypatch.delenv(v, raising=False)


@pytest.mark.parametrize("mensagem", ["oi", "qual o estoque do FONE-01?", "me mande a lista de compras", "obrigado!"])
def test_pergunta_simples_no_recruta_e_cabo_vai_para_o_haiku(mensagem):
    assert roteador_ia.escolher_modelo("recruta", mensagem, False) == MODELO_ECONOMICO
    assert roteador_ia.escolher_modelo("cabo", mensagem, False) == MODELO_ECONOMICO


@pytest.mark.parametrize(
    "mensagem",
    [
        "Por que o FONE-01 está em ruptura?",
        "qual a melhor estratégia para a Black Friday?",
        "como negociar com o fornecedor?",
        "compare os dois cenários",
        "x" * 300,
    ],
)
def test_pedido_de_raciocinio_ou_mensagem_longa_fica_no_principal(mensagem):
    assert roteador_ia.escolher_modelo("cabo", mensagem, False) == modelo_configurado()


def test_mensagem_com_planilha_fica_no_principal():
    assert roteador_ia.escolher_modelo("recruta", "oi", True) == modelo_configurado()


def test_ate_o_aceite_passar_haiku_so_no_recruta_e_cabo():
    for plano in ("essencial", "pro_start", "pro"):
        assert roteador_ia.escolher_modelo(plano, "oi", False) == modelo_configurado()


def test_planos_do_haiku_e_desligar_vem_da_configuracao(monkeypatch):
    monkeypatch.setenv("ALFRED_HAIKU_PLANOS", "recruta,cabo,essencial")
    assert roteador_ia.escolher_modelo("essencial", "oi", False) == MODELO_ECONOMICO
    monkeypatch.setenv("ALFRED_ROTEADOR_IA", "0")
    assert roteador_ia.escolher_modelo("recruta", "oi", False) == modelo_configurado()


def test_historico_mantem_6_trocas_e_resume_o_comeco_sem_numeros():
    historico = []
    for i in range(10):
        historico += [
            {"role": "user", "content": f"pergunta {i} sobre o SKU-{i} com 1234 unidades"},
            {"role": "assistant", "content": f"resposta {i}"},
        ]
    mantido = ai_report._historico_seguro(historico)
    assert len(mantido) == 12 and mantido[0]["content"].startswith("pergunta 4")
    resumo = ai_report._resumo_do_historico_antigo(historico)
    assert "pergunta" in resumo and not any(ch.isdigit() for ch in resumo)
    assert len(resumo) <= ai_report.MAX_CARACTERES_RESUMO
    assert ai_report._resumo_do_historico_antigo(historico[:12]) == ""  # cabe inteiro: sem resumo


def test_chamada_leva_resumo_e_usa_o_modelo_escolhido(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "teste-ficticio")
    capturado = {}

    def criar(*a, **k):
        def create(**kw):
            capturado.update(kw)
            return SimpleNamespace(
                stop_reason="end_turn",
                content=[SimpleNamespace(type="text", text="===GERAR_DOCUMENTOS===\nnao\n===CONSULTAR_HISTORICO===\nnenhum\n===REPLY===\nOk.")],
                usage=SimpleNamespace(input_tokens=10, output_tokens=2, cache_read_input_tokens=0, cache_creation_input_tokens=0),
            )

        return SimpleNamespace(messages=SimpleNamespace(create=create))

    monkeypatch.setattr(ai_report, "_criar_cliente", criar)
    historico = []
    for i in range(10):
        historico += [{"role": "user", "content": f"assunto {i}"}, {"role": "assistant", "content": f"r{i}"}]
    from tests.test_validador_ia import _payload_real

    ai_report.gerar_resposta_chat("oi", _payload_real(), False, historico, modelo=MODELO_ECONOMICO)
    assert capturado["model"] == MODELO_ECONOMICO
    assert capturado["messages"][0]["content"].startswith("Resumo do começo")
    assert len(capturado["messages"]) == 2 + 12 + 1


def test_prompt_do_sistema_e_cacheado():
    blocos = _montar_system_chat()
    assert blocos[0]["cache_control"] == {"type": "ephemeral"}
