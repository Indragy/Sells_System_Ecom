"""Item 15: tempo máximo da função na Vercel, orçamento de tempo por pedido,
tempos limite e retentativas explícitos."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import ai_report  # noqa: E402
import config_ia  # noqa: E402
from tests.test_validador_ia import _cliente_falso, _payload_real  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent


def test_vercel_json_declara_tempo_maximo_maior_que_o_orcamento_do_pedido():
    cfg = json.loads((RAIZ / "vercel.json").read_text(encoding="utf-8"))
    assert "builds" not in cfg  # "functions" não pode ser usado junto com "builds"
    funcao = cfg["functions"]["api/index.py"]
    assert funcao["maxDuration"] >= config_ia.ORCAMENTO_SEGUNDOS_PEDIDO + 5
    for pasta in ("data", "src", "public", "knowledge"):
        assert pasta in funcao["includeFiles"]
    assert cfg["rewrites"] == [{"source": "/(.*)", "destination": "/api/index.py"}]


def test_tempo_da_ia_nunca_passa_do_que_sobra_do_orcamento(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "teste")
    pedidos = []
    texto = "===GERAR_DOCUMENTOS===\nnao\n===CONSULTAR_HISTORICO===\nnenhum\n===REPLY===\nOk."

    def criar(timeout, max_retries=None):
        pedidos.append((timeout, max_retries))
        return _cliente_falso(texto)

    monkeypatch.setattr(ai_report, "_criar_cliente", criar)
    ai_report.gerar_resposta_chat("oi", None, False, prazo=time.monotonic() + 12)
    timeout, retentativas = pedidos[0]
    assert timeout <= 12 and retentativas == 0  # não cabe uma retentativa em 12 s


def test_sem_tempo_para_a_ia_sai_so_a_conta_sem_chamar_a_ia(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "teste")
    chamou = []
    monkeypatch.setattr(ai_report, "_criar_cliente", lambda timeout, max_retries=None: chamou.append(1))
    uso = {}
    dados = _payload_real()
    reply, docs, _, _ = ai_report.gerar_resposta_chat("analise e sugira compras", dados, False, uso=uso,
                                                       prazo=time.monotonic() + 1)
    assert not chamou
    assert "só as contas do Alfred" in reply and docs
    assert uso["ia_falhou"] and uso["motivo_falha"] == "orcamento_de_tempo_esgotado"


def test_api_passa_prazo_dentro_do_orcamento(monkeypatch):
    sys.path.insert(0, str(RAIZ / "api"))
    import index
    from fastapi.testclient import TestClient

    import rotas.chat as rotas_chat

    visto = {}

    def ia_falsa(mensagem, payload, arquivos_novos, historico=None, modelo=None, uso=None, prazo=None, **_kw):
        visto["restante"] = prazo - time.monotonic()
        return "Olá.", {}, None, payload

    monkeypatch.setattr(rotas_chat, "gerar_resposta_chat", ia_falsa)
    assert TestClient(index.app).post("/api/chat", data={"message": "oi"}).status_code == 200
    assert 0 < visto["restante"] <= config_ia.ORCAMENTO_SEGUNDOS_PEDIDO - 3
