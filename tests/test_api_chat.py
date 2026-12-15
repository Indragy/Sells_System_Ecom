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


def test_upload_de_arquivo_corrompido_vira_mensagem_amigavel_no_chat_e_nunca_500():
    client = TestClient(app, raise_server_exceptions=False)
    resposta = client.post(
        "/api/chat",
        data={"message": "analise"},
        files=[
            ("files", ("vendas.csv", b"\x00\xff\xfe lixo binario", "text/csv")),
            ("files", ("estoque.csv", ESTOQUE_CSV, "text/csv")),
            ("files", ("fornecedores.csv", FORNECEDORES_CSV, "text/csv")),
        ],
    )
    # No chat, problema de formato vira uma resposta na própria conversa
    # (mesmo padrão dos outros erros de planilha), nunca um 500.
    assert resposta.status_code == 200
    assert "problema de formato" in resposta.json()["reply"]
    assert "Traceback" not in resposta.text


def test_contexto_comprimido_vale_como_o_cru_e_resposta_sai_em_gzip():
    """Etapa 4: o navegador manda a análise anterior em gzip (limite de 4,5 MB
    por pedido na Vercel) e a resposta grande volta comprimida."""
    import gzip
    import json

    client = TestClient(app)
    resposta_1 = client.post(
        "/api/chat", data={"message": "analise e sugira compras no máximo 10% do faturamento"}, files=_arquivos()
    )
    assert resposta_1.headers.get("content-encoding") == "gzip"
    payload_1 = resposta_1.json()["analysis_context"]
    gz = gzip.compress(json.dumps(payload_1).encode())
    resposta_2 = client.post(
        "/api/chat",
        data={"message": "analise e sugira compras de novo"},
        files=_arquivos() + [("analysis_context_gz", ("contexto.json.gz", gz, "application/gzip"))],
    )
    assert resposta_2.status_code == 200
    assert resposta_2.json()["analysis_context"]["financeiro"]["teto_orcamento_percentual"] == 10


def test_bomba_de_compressao_no_contexto_vira_sem_contexto(monkeypatch):
    import gzip

    from rotas import chat as rota_chat

    monkeypatch.setattr(rota_chat, "MAX_BYTES_CONTEXTO_DESCOMPRIMIDO", 1000)
    assert rota_chat._descomprimir_contexto(gzip.compress(b"0" * 100_000)) == "null"
    assert rota_chat._descomprimir_contexto(b"nao e gzip") == "null"
    assert rota_chat._descomprimir_contexto(gzip.compress(b'{"a": 1}')) == '{"a": 1}'


def test_health_completo_sem_banco_nem_redis_configurados(monkeypatch):
    monkeypatch.delenv("UPSTASH_REDIS_REST_URL", raising=False)
    resposta = TestClient(app).get("/api/health/completo")
    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok", "banco": "nao_configurado", "redis": "nao_configurado"}


def test_health_completo_responde_503_quando_redis_cai(monkeypatch):
    import protecao

    monkeypatch.setenv("UPSTASH_REDIS_REST_URL", "https://redis.exemplo")
    monkeypatch.setenv("UPSTASH_REDIS_REST_TOKEN", "ficticio")

    def cai(*_a, **_k):
        raise ConnectionError("fora do ar")

    monkeypatch.setattr(protecao, "_enviar_upstash", cai)
    resposta = TestClient(app).get("/api/health/completo")
    assert resposta.status_code == 503
    assert resposta.json()["redis"] == "falhou"
    assert "redis.exemplo" not in resposta.text


def test_contexto_inalterado_volta_com_a_mesma_assinatura_e_alterado_e_reassinado():
    # Item 11: não reassinar a análise que voltou conferida e não mudou.
    import json

    import contexto_assinado

    client = TestClient(app)
    payload_1 = client.post("/api/chat", data={"message": "analise"}, files=_arquivos()).json()["analysis_context"]
    assinatura_1 = payload_1[contexto_assinado.CAMPO]

    chamadas = []
    original = contexto_assinado.assinar

    def contar(p, t):
        chamadas.append(t)
        return original(p, t)

    import rotas.chat as rota_chat

    rota_chat.assinar = contar
    try:
        resposta = client.post("/api/chat", data={"message": "e agora?", "analysis_context": json.dumps(payload_1)})
        # Sem mudança: o contexto não volta (o navegador mantém o seu) e nada é reassinado.
        assert resposta.status_code == 200 and "analysis_context" not in resposta.json() and chamadas == []
        # O que o navegador mantém continua aceito na mensagem seguinte.
        assert contexto_assinado.conferir(payload_1, "default") is not None
        # Com teto novo, o plano muda: assinatura nova, conferida.
        resposta = client.post(
            "/api/chat",
            data={"message": "no máximo 10% do faturamento", "analysis_context": json.dumps(payload_1)},
        )
        payload_3 = resposta.json()["analysis_context"]
        assert chamadas and payload_3[contexto_assinado.CAMPO] != assinatura_1
        assert contexto_assinado.conferir(payload_3, "default") is not None
    finally:
        rota_chat.assinar = original
