"""Auditoria de 10/11/2026, achado 2: POST /api/chat dava 500
('NaTType' object has no attribute 'normalize') quando nenhuma venda
sobrava — canais 'shopee'/'mercado_livre'/'site' eram todos rejeitados, e
arquivo vazio ou só com datas inválidas também zerava as vendas."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import index  # noqa: E402

from ingest import SchemaError, carregar_dados  # noqa: E402
from tests.test_importacao_robusta import _arquivo  # noqa: E402

CAB = "data,sku,canal,quantidade,preco_unitario\n"
ESTOQUE = "sku,descricao,quantidade_estoque,estoque_minimo,custo_unitario,unidades_em_transito\nA,Fone,10,5,20.0,0\n"
FORN = "fornecedor,sku,custo_unitario,prazo_entrega_dias,pedido_minimo,prazo_pagamento_dias\nF1,A,20.0,15,10,30\n"


def _vendas(canais):
    linhas = [f"2026-10-{d:02d},A,{canais[d % len(canais)]},2,50.0" for d in range(1, 29)]
    return CAB + "\n".join(linhas) + "\n"


def _chat(vendas):
    arqs = [("files", (n, c.encode(), "text/csv")) for n, c in
            (("vendas.csv", vendas), ("estoque.csv", ESTOQUE), ("fornecedores.csv", FORN))]
    return TestClient(index.app, raise_server_exceptions=False).post(
        "/api/chat", data={"message": "analise e sugira compras"}, files=arqs)


def test_nomes_de_canal_em_minusculo_e_com_sublinhado_sao_reconhecidos():
    dados = carregar_dados(_arquivo(_vendas(["shopee", "mercado_livre", "MercadoLivre", "site"]), "vendas.csv"),
                           _arquivo(ESTOQUE, "estoque.csv"), _arquivo(FORN, "fornecedores.csv"))
    assert len(dados.vendas) == 28
    assert set(dados.vendas["canal"]) == {"Shopee", "Mercado Livre", "Site próprio"}
    assert any("canal" in a and "mercado_livre" in a for a in dados.avisos)


def test_formato_do_dono_com_canais_em_minusculo_responde_200():
    r = _chat(_vendas(["shopee", "mercado_livre", "site"]))
    assert r.status_code == 200, r.text
    assert r.json()["analysis_context"]["skus"]


@pytest.mark.parametrize(
    "vendas, trecho",
    [
        (CAB, "nenhuma linha de venda"),
        (_vendas(["Shopee"]).replace("2026-10-", "31/02/20"), "valor inválido em data"),
        (_vendas(["Magalu"]), "canal desconhecido"),
    ],
    ids=["vazio", "todas-as-datas-invalidas", "canal-desconhecido"],
)
def test_sem_nenhuma_venda_valida_responde_mensagem_clara_e_nunca_500(vendas, trecho):
    with pytest.raises(SchemaError, match=trecho):
        carregar_dados(_arquivo(vendas, "vendas.csv"), _arquivo(ESTOQUE, "estoque.csv"), _arquivo(FORN, "fornecedores.csv"))
    r = _chat(vendas)
    assert r.status_code == 200, r.text
    assert trecho in r.json()["reply"]


def test_analise_recusa_hoje_vazio_com_mensagem_e_nao_estoura_no_meio_da_conta():
    import pandas as pd

    from analysis import analisar_skus

    dados = carregar_dados(_arquivo(_vendas(["Shopee"]), "vendas.csv"), _arquivo(ESTOQUE, "estoque.csv"),
                           _arquivo(FORN, "fornecedores.csv"))
    with pytest.raises(ValueError, match="data de referência"):
        analisar_skus(dados.vendas, dados.estoque, dados.fornecedores, hoje=pd.NaT)


def test_vendas_com_data_no_futuro_sao_analisadas_com_aviso():
    import pandas as pd

    futuro = (pd.Timestamp.today().normalize() + pd.Timedelta(days=200)).strftime("%Y-%m")
    vendas = _vendas(["Shopee"]).replace("2026-10", futuro)
    dados = carregar_dados(_arquivo(vendas, "vendas.csv"), _arquivo(ESTOQUE, "estoque.csv"), _arquivo(FORN, "fornecedores.csv"))
    assert len(dados.vendas) == 28
    assert any("futuro" in a for a in dados.avisos)


def test_sem_id_pedido_linhas_identicas_sao_mantidas_mas_avisadas():
    vendas = _vendas(["Shopee"])
    corpo = vendas.split("\n", 1)[1]
    dados = carregar_dados(_arquivo(vendas + corpo.splitlines()[0] + "\n" + corpo.splitlines()[1] + "\n", "vendas.csv"),
                           _arquivo(ESTOQUE, "estoque.csv"), _arquivo(FORN, "fornecedores.csv"))
    assert len(dados.vendas) == 30  # sem número do pedido não dá para saber se é repetição
    aviso = next(a for a in dados.avisos if "idêntica" in a)
    assert "2 linha(s)" in aviso and "id_pedido" in aviso


def test_nenhum_produto_com_fornecedor_valido_responde_mensagem_clara():
    forn_invalido = FORN.replace(",15,10,", ",0,10,")  # prazo de entrega 0: linha rejeitada
    with pytest.raises(SchemaError, match="nenhum produto"):
        carregar_dados(_arquivo(_vendas(["Shopee"]), "vendas.csv"), _arquivo(ESTOQUE, "estoque.csv"),
                       _arquivo(forn_invalido, "fornecedores.csv"))
    arqs = [("files", (n, c.encode(), "text/csv")) for n, c in
            (("vendas.csv", _vendas(["Shopee"])), ("estoque.csv", ESTOQUE), ("fornecedores.csv", forn_invalido))]
    r = TestClient(index.app, raise_server_exceptions=False).post("/api/chat", data={"message": "analise"}, files=arqs)
    assert r.status_code == 200 and "nenhum produto" in r.json()["reply"]
    assert "prazo" in r.json()["reply"] or "lead_time" in r.json()["reply"]


def test_planilha_de_estoque_so_com_cabecalho_responde_mensagem_clara():
    so_cabecalho = "sku,descricao,quantidade_estoque\n"
    with pytest.raises(SchemaError, match="nenhum produto"):
        carregar_dados(_arquivo(_vendas(["Shopee"]), "vendas.csv"), _arquivo(so_cabecalho, "estoque.csv"),
                       _arquivo(FORN, "fornecedores.csv"))
