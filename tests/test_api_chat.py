"""
Testes de ponta a ponta para o endpoint /api/chat (api/index.py), rodando em
modo mock (sem ANTHROPIC_API_KEY) — o suficiente para exercitar a orquestração
real (ingest -> analysis -> aplicação do teto de orçamento -> documentos),
sem depender de rede nem da API da Anthropic.

Sem SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY configuradas, o histórico
persistente (upsert_pedidos/registrar_interacao) levanta HistoricoIndisponivel,
que api/index.py já trata como best-effort — por isso esses testes não
precisam de nenhum Supabase real nem de monkeypatch para esse lado.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import pytest
from fastapi.testclient import TestClient

from index import app  # noqa: E402

VENDAS_CSV = """id_pedido,data_venda,canal,sku,produto,categoria,quantidade,preco_unitario,preco_total,status_pedido
1,15/08/2026,Mercado Livre,SKU001,Fone Bluetooth,Eletronicos,3,89.90,269.70,Entregue
2,16/08/2026,Shopee,SKU001,Fone Bluetooth,Eletronicos,2,92.50,185.00,Entregue
"""

ESTOQUE_CSV = """sku,produto,categoria,estoque_disponivel,deposito
SKU001,Fone Bluetooth,Eletronicos,5,Central
"""

FORNECEDORES_CSV = """sku,produto,categoria,fornecedor,contato_fornecedor,prazo_entrega_dias,pedido_minimo_unidades,preco_custo_unitario,observacoes
SKU001,Fone Bluetooth,Eletronicos,Fornecedor XPTO,contato@xpto.com,5,200,"R$ 55,00",Bom fornecedor
"""


@pytest.fixture(autouse=True)
def _sem_anthropic_nem_supabase(monkeypatch):
    # Garante modo mock (determinístico) e nenhuma tentativa de persistência real.
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    monkeypatch.delenv("APP_ACCESS_CODE", raising=False)


def _arquivos():
    return [
        ("files", ("vendas.csv", VENDAS_CSV, "text/csv")),
        ("files", ("estoque.csv", ESTOQUE_CSV, "text/csv")),
        ("files", ("fornecedores.csv", FORNECEDORES_CSV, "text/csv")),
    ]


def test_teto_de_orcamento_e_mantido_ao_reenviar_planilhas_sem_repetir_o_percentual():
    """Reproduz a reclamação original do usuário ("o Alfred deve seguir ordens"),
    mas no cenário de reenvio de planilhas: um teto definido numa mensagem
    anterior não pode ser descartado silenciosamente só porque a mensagem
    seguinte, com arquivos novos, não repete o percentual."""
    client = TestClient(app)

    resposta_1 = client.post(
        "/api/chat",
        data={"message": "analise e sugira compras no máximo 10% do faturamento"},
        files=_arquivos(),
    )
    assert resposta_1.status_code == 200
    corpo_1 = resposta_1.json()
    payload_1 = corpo_1["analysis_context"]
    assert payload_1["financeiro"]["teto_orcamento_percentual"] == 10

    resposta_2 = client.post(
        "/api/chat",
        data={
            "message": "analise e sugira compras de novo",
            "analysis_context": __import__("json").dumps(payload_1),
        },
        files=_arquivos(),
    )
    assert resposta_2.status_code == 200
    corpo_2 = resposta_2.json()
    payload_2 = corpo_2["analysis_context"]

    assert payload_2["financeiro"]["teto_orcamento_percentual"] == 10
    assert "mantive o teto de orçamento de 10%" in corpo_2["reply"]


def test_teto_de_orcamento_novo_na_mensagem_sobrescreve_o_anterior_sem_aviso_de_heranca():
    client = TestClient(app)

    resposta_1 = client.post(
        "/api/chat",
        data={"message": "analise e sugira compras no máximo 10% do faturamento"},
        files=_arquivos(),
    )
    payload_1 = resposta_1.json()["analysis_context"]

    resposta_2 = client.post(
        "/api/chat",
        data={
            "message": "analise de novo, agora no máximo 80% do faturamento",
            "analysis_context": __import__("json").dumps(payload_1),
        },
        files=_arquivos(),
    )
    corpo_2 = resposta_2.json()
    payload_2 = corpo_2["analysis_context"]

    assert payload_2["financeiro"]["teto_orcamento_percentual"] == 80
    assert "mantive o teto de orçamento" not in corpo_2["reply"]


def test_promocoes_planejadas_enviadas_no_chat_chegam_na_previsao():
    """Fase 2: um arquivo com "promo" no nome é lido como promoções
    planejadas e repassado à previsão (aparece por SKU no payload)."""
    promos = "sku,data_inicio,data_fim,descricao\nSKU001,2026-08-20,2026-08-25,Semana do Fone\n"
    client = TestClient(app)
    resposta = client.post(
        "/api/chat",
        data={"message": "analise e sugira compras"},
        files=_arquivos() + [("files", ("promocoes_planejadas.csv", promos, "text/csv"))],
    )
    assert resposta.status_code == 200
    sku = resposta.json()["analysis_context"]["skus"][0]
    assert sku["fonte_velocidade"] == "previsao"
    assert "Semana do Fone" in " ".join(sku["avisos_previsao"])  # sem histórico de promoção: avisa e não aplica
