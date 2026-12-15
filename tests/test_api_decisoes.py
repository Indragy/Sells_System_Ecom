"""Testes de ponta a ponta para /api/decisoes, /api/decisoes/resultado e
/api/decisoes/painel (api/index.py) — ver src/decisoes.py para a lógica em
si. Mesmo padrão de test_api_backtest.py."""
from __future__ import annotations

import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import pytest
from fastapi.testclient import TestClient
from index import app  # noqa: E402

import decisoes  # noqa: E402

VENDAS_CSV_LINHAS = ["data,sku,canal,quantidade,preco_unitario"]
for _i in range(40):
    _dia = datetime.date(2026, 8, 1) + datetime.timedelta(days=_i)
    VENDAS_CSV_LINHAS.append(f"{_dia.strftime('%d/%m/%Y')},SKU001,Mercado Livre,10,50.00")
VENDAS_CSV = "\n".join(VENDAS_CSV_LINHAS) + "\n"

ESTOQUE_CSV = """sku,produto,estoque_atual,estoque_minimo,deposito
SKU001,Fone Bluetooth,500,0,Central
"""

FORNECEDORES_CSV = """sku,fornecedor,lead_time_dias,lead_time_maximo_dias,quantidade_minima_pedido,custo_unitario,ativo
SKU001,Fornecedor XPTO,2,2,1,30.00,true
"""


@pytest.fixture(autouse=True)
def _sem_acesso_restrito(monkeypatch):
    monkeypatch.delenv("APP_ACCESS_CODE", raising=False)
    monkeypatch.delenv("VERCEL_ENV", raising=False)


def _arquivos():
    return [
        ("files", ("vendas.csv", VENDAS_CSV, "text/csv")),
        ("files", ("estoque.csv", ESTOQUE_CSV, "text/csv")),
        ("files", ("fornecedores.csv", FORNECEDORES_CSV, "text/csv")),
    ]


class _Resposta:
    def __init__(self, data):
        self.data = data


class _TabelaFalsa:
    def __init__(self, armazenamento, nome):
        self._armazenamento = armazenamento
        self._nome = nome
        self._filtros = []
        self._modo = None
        self._payload = None

    def insert(self, registros):
        self._modo = "insert"
        self._payload = registros
        return self

    def select(self, *_args, **_kwargs):
        self._modo = "select"
        return self

    def update(self, valores):
        self._modo = "update"
        self._payload = valores
        return self

    def is_(self, campo, valor):
        self._filtros.append(("is", campo, valor))
        return self

    def lte(self, campo, valor):
        self._filtros.append(("lte", campo, valor))
        return self

    def eq(self, campo, valor):
        self._filtros.append(("eq", campo, valor))
        return self

    def range(self, inicio, fim):
        self._filtros.append(("range", inicio, fim))
        return self

    def execute(self):
        linhas = self._armazenamento.setdefault(self._nome, [])
        if self._modo == "insert":
            for registro in self._payload:
                registro_com_id = dict(registro)
                registro_com_id.setdefault("id", len(linhas) + 1)
                linhas.append(registro_com_id)
            return _Resposta(self._payload)
        if self._modo == "update":
            for filtro in self._filtros:
                if filtro[0] == "eq":
                    campo, valor = filtro[1], filtro[2]
                    for linha in linhas:
                        if linha.get(campo) == valor:
                            linha.update(self._payload)
            return _Resposta([])
        resultado = list(linhas)
        for filtro in self._filtros:
            if filtro[0] == "is" and filtro[2] == "null":
                campo = filtro[1]
                resultado = [l for l in resultado if l.get(campo) is None]
            elif filtro[0] == "lte":
                campo, valor = filtro[1], filtro[2]
                resultado = [l for l in resultado if (l.get(campo) or "") <= valor]
        return _Resposta(resultado)


class _ClientFalso:
    def __init__(self, armazenamento=None):
        self._armazenamento = armazenamento if armazenamento is not None else {}

    def table(self, nome):
        return _TabelaFalsa(self._armazenamento, nome)

    def rpc(self, nome, params):
        # Espelha fechar_decisoes_em_lote (migração 20261214170000): atualiza
        # só as linhas do tenant informado, uma por id.
        assert nome == "fechar_decisoes_em_lote", nome
        linhas = self._armazenamento.setdefault("decisoes_compra", [])
        alteradas = 0
        for r in params["p_resultados"]:
            for linha in linhas:
                # Fixtures desta suíte não trazem tenant_id: assumem o do usuário.
                if linha.get("id") == r["id"] and linha.get("tenant_id", params["p_tenant"]) == params["p_tenant"]:
                    linha.update({k: v for k, v in r.items() if k != "id"})
                    alteradas += 1

        class _R:
            def execute(self_inner):
                return type("Resp", (), {"data": alteradas})()

        return _R()


def test_registrar_decisoes_sem_supabase_configurado_devolve_501(monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)

    client = TestClient(app)
    resposta = client.post(
        "/api/decisoes",
        json={"decisoes": [{"analise_id": "a1", "sku": "SKU001", "decisao": "aceitou"}]},
    )
    assert resposta.status_code == 501


def test_registrar_decisoes_payload_invalido_devolve_400():
    client = TestClient(app)
    resposta = client.post("/api/decisoes", json={"decisoes": []})
    assert resposta.status_code == 400


def test_registrar_decisoes_decisao_fora_da_lista_devolve_400(monkeypatch):
    monkeypatch.setattr(decisoes, "_obter_client", lambda: _ClientFalso())

    client = TestClient(app)
    resposta = client.post(
        "/api/decisoes",
        json={"decisoes": [{"analise_id": "a1", "sku": "SKU001", "decisao": "comprou_tudo"}]},
    )
    assert resposta.status_code == 400


def test_registrar_decisoes_end_to_end_grava_no_client_falso(monkeypatch):
    armazenamento = {}
    monkeypatch.setattr(decisoes, "_obter_client", lambda: _ClientFalso(armazenamento))

    client = TestClient(app)
    resposta = client.post(
        "/api/decisoes",
        json={
            "decisoes": [
                {"analise_id": "a1", "sku": "SKU001", "decisao": "aceitou", "previsao_demanda_diaria": 10.0}
            ]
        },
    )

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["linhas_recebidas"] == 1
    assert corpo["linhas_gravadas"] == 1
    assert len(armazenamento["decisoes_compra"]) == 1


def test_fechar_resultado_decisoes_sem_arquivos_devolve_400():
    client = TestClient(app)
    resposta = client.post("/api/decisoes/resultado", data={})
    assert resposta.status_code == 400


def test_fechar_resultado_decisoes_sem_supabase_devolve_501(monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)

    client = TestClient(app)
    resposta = client.post("/api/decisoes/resultado", data={"periodo_minimo_dias": "0"}, files=_arquivos())
    assert resposta.status_code == 501


def test_fechar_resultado_decisoes_end_to_end(monkeypatch):
    armazenamento = {
        "decisoes_compra": [
            {"id": 1, "sku": "SKU001", "criado_em": "2026-08-02T00:00:00+00:00", "resultado_calculado_em": None},
        ]
    }
    monkeypatch.setattr(decisoes, "_obter_client", lambda: _ClientFalso(armazenamento))

    client = TestClient(app)
    resposta = client.post("/api/decisoes/resultado", data={"periodo_minimo_dias": "0"}, files=_arquivos())

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["decisoes_avaliadas"] == 1
    assert corpo["decisoes_atualizadas"] == 1
    assert armazenamento["decisoes_compra"][0]["resultado_vendeu_qtd"] is not None


def test_painel_decisoes_sem_supabase_devolve_501(monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)

    client = TestClient(app)
    resposta = client.get("/api/decisoes/painel")
    assert resposta.status_code == 501


def test_painel_decisoes_end_to_end(monkeypatch):
    linhas = [
        {"decisao": "aceitou", "categoria": "Eletrônicos", "motivo": None},
        {"decisao": "recusou", "categoria": "Eletrônicos", "motivo": "preco"},
    ]
    monkeypatch.setattr(decisoes, "_obter_client", lambda: _ClientFalso({"decisoes_compra": linhas}))

    client = TestClient(app)
    resposta = client.get("/api/decisoes/painel")

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["total_decisoes"] == 2
    assert corpo["taxa_aceitacao_geral"] == pytest.approx(0.5)
