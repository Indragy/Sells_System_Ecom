"""Direitos do titular (exportar/excluir) e páginas legais — src/conta.py e
rotas em api/index.py. Banco, login e Stripe são falsos em memória."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import index  # noqa: E402
import pytest
from fastapi.testclient import TestClient

import auth  # noqa: E402
import conta  # noqa: E402

EMPRESA = {
    "ALFRED_EMPRESA_RAZAO_SOCIAL": "Exemplo Tecnologia Ltda",
    "ALFRED_EMPRESA_CNPJ": "12.345.678/0001-90",
    "ALFRED_EMPRESA_ENDERECO": "Av. Paulista, 1000 — São Paulo/SP",
    "ALFRED_DPO_NOME": "Maria Encarregada",
    "ALFRED_DPO_EMAIL": "privacidade@exemplo.com.br",
    "ALFRED_EMAIL_SUPORTE": "suporte@exemplo.com.br",
}


class _Consulta:
    def __init__(self, banco, nome):
        self.banco, self.nome, self.filtros, self.modo = banco, nome, [], "select"

    def select(self, *_a, **_k):
        return self

    def delete(self):
        self.modo = "delete"
        return self

    def eq(self, campo, valor):
        self.filtros.append((campo, valor))
        return self

    def range(self, inicio, fim):
        self.intervalo = (inicio, fim)
        return self

    def execute(self):
        linhas = self.banco.setdefault(self.nome, [])
        casa = [l for l in linhas if all(l.get(c) == v for c, v in self.filtros)]
        if self.modo == "delete":
            linhas[:] = [l for l in linhas if l not in casa]
            return type("R", (), {"data": casa})()
        if hasattr(self, "intervalo"):
            casa = casa[self.intervalo[0] : self.intervalo[1] + 1]
        return type("R", (), {"data": casa})()


class _Banco:
    def __init__(self):
        self.tabelas = {
            "pedidos_historico": [{"tenant_id": "empresa-a", "id_pedido": "P1"}, {"tenant_id": "empresa-b", "id_pedido": "P1"}],
            "snapshots_importacao": [{"tenant_id": "empresa-a", "linhas_novas": 1}],
            "chat_logs": [{"tenant_id": "empresa-a", "modo": "mock"}, {"tenant_id": "empresa-b", "modo": "mock"}],
            "decisoes_compra": [{"tenant_id": "empresa-b", "sku": "X"}],
            "assinaturas": [
                {"tenant_id": "empresa-a", "status": "active", "stripe_subscription_id": "sub_a"},
                {"tenant_id": "empresa-b", "status": "active", "stripe_subscription_id": "sub_b"},
            ],
        }

    def table(self, nome):
        return _Consulta(self.tabelas, nome)


@pytest.fixture
def ambiente(monkeypatch):
    banco = _Banco()
    for chave, valor in EMPRESA.items():
        monkeypatch.setenv(chave, valor)
    monkeypatch.setenv("SUPABASE_URL", "https://exemplo.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "anon")
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_x")
    monkeypatch.delenv("STRIPE_PRICE_ID", raising=False)  # sem paywall: estas rotas não dependem dele
    monkeypatch.setattr(conta, "_obter_client", lambda: banco)
    monkeypatch.setattr(
        auth, "_consultar_supabase",
        lambda token: {"id": "empresa-a", "email": "a@exemplo.com"} if token == "token-a" else (_ for _ in ()).throw(auth.NaoAutenticado("x")),
    )
    removidos, cancelados = [], []
    monkeypatch.setattr(conta, "_remover_usuario_do_login", removidos.append)
    import stripe

    monkeypatch.setattr(stripe.Subscription, "cancel", staticmethod(cancelados.append))
    auth._cache.clear()
    return {"banco": banco, "removidos": removidos, "cancelados": cancelados}


def _cliente():
    return TestClient(index.app, raise_server_exceptions=False)


A = {"Authorization": "Bearer token-a"}


def test_exportar_traz_todos_os_dados_da_empresa_e_nenhum_de_outra(ambiente):
    resposta = _cliente().get("/api/conta/exportar", headers=A)
    assert resposta.status_code == 200
    assert "attachment" in resposta.headers["content-disposition"]
    dados = json.loads(resposta.content)
    assert dados["conta"] == {"id": "empresa-a", "email": "a@exemplo.com"}
    assert set(dados["dados"]) == set(conta.TABELAS_DO_CLIENTE)
    todas = [linha for linhas in dados["dados"].values() for linha in linhas]
    assert len(todas) == 4
    assert all(linha["tenant_id"] == "empresa-a" for linha in todas)


def test_exportar_e_excluir_exigem_login(ambiente):
    assert _cliente().get("/api/conta/exportar").status_code == 401
    assert _cliente().post("/api/conta/excluir", json={"confirmacao": "EXCLUIR"}).status_code == 401


def test_excluir_sem_confirmacao_nao_apaga_nada(ambiente):
    resposta = _cliente().post("/api/conta/excluir", json={}, headers=A)
    assert resposta.status_code == 400
    assert len(ambiente["banco"].tabelas["pedidos_historico"]) == 2
    assert ambiente["cancelados"] == [] and ambiente["removidos"] == []


def test_excluir_apaga_tudo_da_empresa_cancela_cobranca_e_remove_login(ambiente):
    resposta = _cliente().post("/api/conta/excluir", json={"confirmacao": "EXCLUIR"}, headers=A)
    assert resposta.status_code == 200, resposta.text
    tabelas = ambiente["banco"].tabelas
    assert all(linha["tenant_id"] != "empresa-a" for linhas in tabelas.values() for linha in linhas)
    # A outra empresa continua intacta.
    assert tabelas["pedidos_historico"] == [{"tenant_id": "empresa-b", "id_pedido": "P1"}]
    assert tabelas["assinaturas"][0]["tenant_id"] == "empresa-b"
    assert ambiente["cancelados"] == ["sub_a"]
    assert ambiente["removidos"] == ["empresa-a"]


def test_se_o_cancelamento_no_stripe_falhar_nada_e_apagado(ambiente, monkeypatch):
    import stripe

    def falha(_id):
        raise RuntimeError("Stripe fora do ar")

    monkeypatch.setattr(stripe.Subscription, "cancel", staticmethod(falha))
    resposta = _cliente().post("/api/conta/excluir", json={"confirmacao": "EXCLUIR"}, headers=A)
    assert resposta.status_code == 503
    assert len(ambiente["banco"].tabelas["pedidos_historico"]) == 2
    assert ambiente["removidos"] == []


@pytest.mark.parametrize("rota, titulo", [("/termos", "Termos de Uso"), ("/privacidade", "Política de Privacidade")])
def test_paginas_legais_sao_publicas_e_trazem_os_dados_reais_da_empresa(ambiente, rota, titulo):
    resposta = _cliente().get(rota)
    assert resposta.status_code == 200
    assert resposta.headers["content-type"].startswith("text/html")
    pagina = resposta.text
    assert f"<title>{titulo} — Alfred</title>" in pagina
    assert "Exemplo Tecnologia Ltda" in pagina and "12.345.678/0001-90" in pagina
    assert "{{" not in pagina and "não configurada" not in pagina


def test_politica_de_privacidade_tem_o_que_a_lgpd_exige(ambiente):
    pagina = _cliente().get("/privacidade").text
    for trecho in ("Maria Encarregada", "privacidade@exemplo.com.br", "art. 7º", "art. 18", "art. 33", "ANPD", "Stripe", "Anthropic"):
        assert trecho in pagina, trecho


def test_dados_da_empresa_sao_escapados_no_html(ambiente, monkeypatch):
    monkeypatch.setenv("ALFRED_EMPRESA_RAZAO_SOCIAL", "<script>alert(1)</script> Ltda")
    pagina = _cliente().get("/termos").text
    assert "<script>alert(1)</script>" not in pagina
    assert "&lt;script&gt;" in pagina
