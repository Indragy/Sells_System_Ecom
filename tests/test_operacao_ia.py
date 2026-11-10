"""Item 14: modelo em configuração, tokens/custo registrados por execução e
resposta só com as contas (relatório parcial) quando a IA falha."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import ai_report  # noqa: E402
import config_ia  # noqa: E402
from tests.test_validador_ia import PAYLOAD, _cliente_falso, _payload_real  # noqa: E402


def test_modelo_vem_da_configuracao(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_MODEL", raising=False)
    monkeypatch.delenv("ALFRED_MODELO_IA", raising=False)
    assert config_ia.modelo_configurado() == "claude-sonnet-5"
    monkeypatch.setenv("ALFRED_MODELO_IA", "claude-sonnet-5-5")
    assert config_ia.modelo_configurado() == "claude-sonnet-5-5"


def test_nao_ha_id_de_modelo_escrito_no_codigo_fora_da_configuracao():
    raiz = Path(__file__).resolve().parent.parent
    for arquivo in [*(raiz / "src").glob("*.py"), raiz / "api" / "index.py"]:
        if arquivo.name == "config_ia.py":
            continue
        assert '"claude-' not in arquivo.read_text(encoding="utf-8"), arquivo.name


def test_uso_soma_tokens_e_estima_custo():
    registro = config_ia.novo_registro_uso("claude-sonnet-5")
    config_ia.somar_uso(registro, SimpleNamespace(input_tokens=1_000_000, output_tokens=100_000,
                                                  cache_read_input_tokens=0, cache_creation_input_tokens=0))
    assert registro["custo_estimado_usd"] == pytest.approx(2.0 + 1.0)
    registro_desconhecido = config_ia.novo_registro_uso("modelo-x")
    config_ia.somar_uso(registro_desconhecido, SimpleNamespace(input_tokens=10, output_tokens=1))
    assert registro_desconhecido["custo_estimado_usd"] is None


def test_chat_preenche_o_registro_de_uso(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "teste")
    texto = "===GERAR_DOCUMENTOS===\nnao\n===CONSULTAR_HISTORICO===\nnenhum\n===REPLY===\nOk."
    monkeypatch.setattr(ai_report, "_criar_cliente", lambda timeout, **_: _cliente_falso(texto))
    uso = {}
    ai_report.gerar_resposta_chat("oi", PAYLOAD, False, uso=uso)
    assert uso["tokens_entrada"] == 100 and uso["tokens_saida"] == 20 and uso["chamadas"] == 1
    assert uso["custo_estimado_usd"] > 0


def _cliente_que_falha(exc):
    def criar(**kw):
        raise exc
    return SimpleNamespace(messages=SimpleNamespace(create=criar))


@pytest.mark.parametrize("tipo", ["timeout", "conexao"])
def test_ia_fora_do_ar_devolve_so_as_contas_quando_ha_dados(monkeypatch, tipo):
    import anthropic

    pedido = httpx.Request("POST", "https://api.anthropic.com")
    exc = anthropic.APITimeoutError(request=pedido) if tipo == "timeout" else anthropic.APIConnectionError(request=pedido)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "teste")
    monkeypatch.setattr(ai_report, "_criar_cliente", lambda timeout, **_: _cliente_que_falha(exc))
    uso = {}
    dados = _payload_real()
    reply, docs, periodo, payload = ai_report.gerar_resposta_chat("analise e sugira compras", dados, False, uso=uso)
    assert "só as contas do Alfred" in reply and ai_report._resumo_curto(dados) in reply
    assert set(docs) == set(ai_report.NOMES_DOCUMENTOS)  # os documentos são Python: saem mesmo sem IA
    assert uso["ia_falhou"] is True


def test_ia_fora_do_ar_sem_dados_continua_erro(monkeypatch):
    import anthropic

    exc = anthropic.APIConnectionError(request=httpx.Request("POST", "https://api.anthropic.com"))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "teste")
    monkeypatch.setattr(ai_report, "_criar_cliente", lambda timeout, **_: _cliente_que_falha(exc))
    with pytest.raises(anthropic.APIError):
        ai_report.gerar_resposta_chat("oi", None, False)


def test_api_registra_e_devolve_tokens_e_custo(monkeypatch, capsys):
    import json as _json

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))
    import index
    from fastapi.testclient import TestClient

    import rotas.chat as rotas_chat

    def ia_falsa(mensagem, payload, arquivos_novos, historico=None, modelo=None, uso=None, prazo=None, **_kw):
        uso.update(config_ia.novo_registro_uso("claude-sonnet-5"), chamadas=1, tokens_entrada=500,
                   tokens_saida=50, custo_estimado_usd=0.0015)
        return "Olá.", {}, None, payload

    monkeypatch.setattr(rotas_chat, "gerar_resposta_chat", ia_falsa)
    resposta = TestClient(index.app).post("/api/chat", data={"message": "oi"})
    assert resposta.status_code == 200
    assert resposta.json()["uso_ia"]["tokens_entrada"] == 500
    linhas = [_json.loads(x) for x in capsys.readouterr().out.splitlines() if x.startswith("{")]
    assert any(x["evento"] == "uso_ia" and x["custo_estimado_usd"] == 0.0015 for x in linhas)
