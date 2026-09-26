"""
Teste para src/chat_logs.py: sem SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY
configuradas, registrar_interacao levanta HistoricoIndisponivel em vez de
travar ou falhar silenciosamente — é esse contrato que api/index.py depende
para nunca deixar uma falha de log derrubar a resposta do chat.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from chat_logs import registrar_interacao  # noqa: E402
from historico import HistoricoIndisponivel  # noqa: E402


def test_registrar_interacao_sem_supabase_configurado_levanta_erro_especifico(monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)

    with pytest.raises(HistoricoIndisponivel):
        registrar_interacao(
            mensagem_usuario="qual foi o faturamento do mês passado?",
            resposta_ia="Não encontrei nenhum pedido no histórico...",
            modo="mock",
            gerou_documentos=False,
            periodo_historico_solicitado="mes_anterior",
            teve_analise_contexto=False,
        )
