"""
Testes para src/chat_logs.py: sem SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY
configuradas, tanto registrar_interacao quanto obter_estatisticas levantam
HistoricoIndisponivel em vez de travar ou falhar silenciosamente — é esse
contrato que api/index.py depende para nunca deixar uma falha de log/leitura
derrubar a resposta do chat ou o dashboard. A agregação de obter_estatisticas
é testada à parte, com um cliente Supabase falso (sem precisar de rede).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import chat_logs  # noqa: E402
from chat_logs import obter_estatisticas, registrar_interacao  # noqa: E402
from historico import HistoricoIndisponivel  # noqa: E402


def test_registrar_interacao_sem_supabase_configurado_levanta_erro_especifico(monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)

    with pytest.raises(HistoricoIndisponivel):
        registrar_interacao(
            modo="mock",
            gerou_documentos=False,
            periodo_historico_solicitado="mes_anterior",
            teve_analise_contexto=False, tenant_id="empresa-a"
        )


def test_obter_estatisticas_sem_supabase_configurado_levanta_erro_especifico(monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)

    with pytest.raises(HistoricoIndisponivel):
        obter_estatisticas(tenant_id="empresa-a")


class _TabelaFalsa:
    def __init__(self, linhas):
        self._linhas = linhas

    def select(self, *_args, **_kwargs):
        return self

    def eq(self, campo, valor):
        self._linhas = [linha for linha in self._linhas if linha.get(campo) == valor]
        return self

    def execute(self):
        return type("Resposta", (), {"data": self._linhas})()


class _ClientFalso:
    def __init__(self, linhas, tenant_id="empresa-a"):
        # Linhas sem tenant explícito pertencem à empresa dos testes.
        self._linhas = [{"tenant_id": tenant_id, **linha} for linha in linhas]

    def table(self, _nome):
        return _TabelaFalsa(self._linhas)


def test_obter_estatisticas_agrega_corretamente_um_conjunto_conhecido(monkeypatch):
    linhas = [
        {"modo": "anthropic", "gerou_documentos": True, "periodo_historico_solicitado": None},
        {"modo": "anthropic", "gerou_documentos": False, "periodo_historico_solicitado": "mes_anterior"},
        {"modo": "mock", "gerou_documentos": False, "periodo_historico_solicitado": "mes_anterior"},
        {"modo": "mock", "gerou_documentos": False, "periodo_historico_solicitado": "trimestre_atual"},
    ]
    monkeypatch.setattr(chat_logs, "_obter_client", lambda: _ClientFalso(linhas))

    estatisticas = obter_estatisticas(tenant_id="empresa-a")

    assert estatisticas["total_interacoes"] == 4
    assert estatisticas["por_modo"] == {"anthropic": 2, "mock": 2}
    assert estatisticas["com_documentos"] == 1
    assert estatisticas["com_consulta_historico"] == 3
    assert estatisticas["periodos_mais_pedidos"][0] == {"periodo": "mes_anterior", "contagem": 2}


def test_obter_estatisticas_sem_nenhuma_conversa_ainda_fica_zerado(monkeypatch):
    monkeypatch.setattr(chat_logs, "_obter_client", lambda: _ClientFalso([]))

    estatisticas = obter_estatisticas(tenant_id="empresa-a")

    assert estatisticas["total_interacoes"] == 0
    assert estatisticas["por_modo"] == {}
    assert estatisticas["periodos_mais_pedidos"] == []


def test_obter_estatisticas_filtra_por_data(monkeypatch):
    linhas = [
        {"modo": "anthropic", "gerou_documentos": False, "periodo_historico_solicitado": None,
         "criado_em": "2026-08-01T10:00:00+00:00"},
        {"modo": "anthropic", "gerou_documentos": False, "periodo_historico_solicitado": None,
         "criado_em": "2026-09-15T10:00:00+00:00"},
        {"modo": "mock", "gerou_documentos": False, "periodo_historico_solicitado": None,
         "criado_em": "2026-09-30T23:00:00+00:00"},
    ]
    monkeypatch.setattr(chat_logs, "_obter_client", lambda: _ClientFalso(linhas))

    todas = obter_estatisticas(tenant_id="empresa-a")
    assert todas["total_interacoes"] == 3

    so_setembro = obter_estatisticas(desde="2026-09-01", ate="2026-09-30", tenant_id="empresa-a")
    assert so_setembro["total_interacoes"] == 2

    so_dia_15 = obter_estatisticas(desde="2026-09-15", ate="2026-09-15", tenant_id="empresa-a")
    assert so_dia_15["total_interacoes"] == 1


def test_obter_estatisticas_nunca_mistura_conversas_de_outra_empresa(monkeypatch):
    linhas = [
        {"tenant_id": "empresa-a", "modo": "anthropic", "gerou_documentos": True, "periodo_historico_solicitado": None},
        {"tenant_id": "empresa-b", "modo": "mock", "gerou_documentos": False, "periodo_historico_solicitado": None},
        {"tenant_id": "empresa-b", "modo": "mock", "gerou_documentos": False, "periodo_historico_solicitado": None},
    ]
    monkeypatch.setattr(chat_logs, "_obter_client", lambda: _ClientFalso(linhas))

    estatisticas = obter_estatisticas(tenant_id="empresa-a")

    assert estatisticas["total_interacoes"] == 1
    assert estatisticas["por_modo"] == {"anthropic": 1}
