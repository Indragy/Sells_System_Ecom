"""Fase 2 — importação robusta (itens 9 e 10 do plano pós-auditoria).

Princípio: analisar tudo o que for válido e listar o resto como rejeitado,
com a planilha (nome real do arquivo), a linha do arquivo e o motivo. Só
problema ESTRUTURAL (arquivo ilegível, coluna obrigatória que não existe)
continua sendo SchemaError.
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from analysis import analisar_skus  # noqa: E402
from ingest import SchemaError, carregar_dados  # noqa: E402

HOJE = pd.Timestamp("2026-11-01")


def _arquivo(texto: str, nome: str) -> io.BytesIO:
    buffer = io.BytesIO(texto.encode("utf-8"))
    buffer.name = nome
    return buffer


def _vendas_csv(skus=("A",), dias=30, sep=",", qtd=2) -> str:
    linhas = [sep.join(["data", "id_pedido", "sku", "canal", "quantidade", "preco_unitario", "status_pedido"])]
    for sku in skus:
        for i in range(dias):
            d = (HOJE - pd.Timedelta(days=dias - i)).date().isoformat()
            linhas.append(sep.join([d, f"{sku}-{i}", sku, "Mercado Livre", str(qtd), "50.0", "Entregue"]))
    return "\n".join(linhas) + "\n"


ESTOQUE = "sku,produto,estoque_atual,deposito,categoria\nA,Produto A,40,Central,Geral\nB,Produto B,10,Central,Geral\n"
FORN = (
    "sku,fornecedor,lead_time_dias,quantidade_minima_pedido,custo_unitario,ativo\n"
    "A,Forn 1,10,10,20.0,sim\n"
    "B,Forn 1,10,10,20.0,sim\n"
)


def _carregar(vendas: str, estoque: str = ESTOQUE, forn: str = FORN, nomes=("vendas.csv", "estoque.csv", "fornecedores.csv")):
    return carregar_dados(_arquivo(vendas, nomes[0]), _arquivo(estoque, nomes[1]), _arquivo(forn, nomes[2]))


# ----------------------------------------------------------------- item 9
def test_sku_sem_fornecedor_nao_derruba_a_base_e_vira_rejeicao_com_linha_e_motivo():
    forn_so_a = "sku,fornecedor,lead_time_dias,quantidade_minima_pedido,custo_unitario,ativo\nA,Forn 1,10,10,20.0,sim\n"
    dados = _carregar(_vendas_csv(("A", "B")), forn=forn_so_a, nomes=("v.csv", "meu_estoque.csv", "forn.csv"))

    assert list(dados.estoque["sku"]) == ["A"]
    rej = [r for r in dados.linhas_rejeitadas if "fornecedor" in r["motivo"]]
    assert len(rej) == 1
    assert rej[0]["planilha"] == "meu_estoque.csv"
    assert rej[0]["linha"] == 3  # cabeçalho = linha 1, A = 2, B = 3
    assert "B" in rej[0]["motivo"]
    assert any("B" in a and "fornecedor" in a for a in dados.avisos)
    res = analisar_skus(dados.vendas, dados.estoque, dados.fornecedores, hoje=HOJE)
    assert list(res.resumo["sku"]) == ["A"]


def test_fornecedor_com_custo_zero_rejeita_so_a_linha():
    forn = FORN + "A,Forn 2,5,10,0,sim\n"
    dados = _carregar(_vendas_csv(), forn=forn)
    assert set(dados.fornecedores["fornecedor"]) == {"Forn 1"}
    rej = [r for r in dados.linhas_rejeitadas if r["planilha"] == "fornecedores.csv"]
    assert len(rej) == 1 and rej[0]["linha"] == 4 and "custo_unitario" in rej[0]["motivo"]


@pytest.mark.parametrize(
    "coluna, valor_ruim",
    [("lead_time_dias", "0"), ("quantidade_minima_pedido", "-3"), ("lead_time_dias", "abc"), ("ativo", "talvez")],
)
def test_fornecedor_com_valor_invalido_rejeita_so_a_linha(coluna, valor_ruim):
    valores = {"sku": "A", "fornecedor": "Forn 2", "lead_time_dias": "5", "quantidade_minima_pedido": "10",
               "custo_unitario": "20", "ativo": "sim"}
    valores[coluna] = valor_ruim
    forn = FORN + ",".join(valores.values()) + "\n"
    dados = _carregar(_vendas_csv(), forn=forn)
    assert set(dados.fornecedores["fornecedor"]) == {"Forn 1"}
    rej = [r for r in dados.linhas_rejeitadas if r["planilha"] == "fornecedores.csv"]
    assert len(rej) == 1 and coluna in rej[0]["motivo"]


def test_venda_com_quantidade_ou_data_invalida_rejeita_so_a_linha():
    texto = _vendas_csv()
    texto += "2026-10-30,X1,A,Mercado Livre,abc,50.0,Entregue\n"
    texto += "31/02/2026,X2,A,Mercado Livre,1,50.0,Entregue\n"
    texto += "2026-10-30,X3,,Mercado Livre,1,50.0,Entregue\n"
    dados = _carregar(texto, nomes=("Vendas Outubro.csv", "estoque.csv", "fornecedores.csv"))
    assert len(dados.vendas) == 30
    rej = sorted(dados.linhas_rejeitadas, key=lambda r: r["linha"])
    assert [r["linha"] for r in rej] == [32, 33, 34]
    assert all(r["planilha"] == "Vendas Outubro.csv" for r in rej)
    assert "quantidade" in rej[0]["motivo"] and "data" in rej[1]["motivo"] and "sku" in rej[2]["motivo"]


def test_estoque_com_quantidade_invalida_rejeita_so_a_linha():
    estoque = ESTOQUE + "C,Produto C,muito,Central,Geral\n"
    dados = _carregar(_vendas_csv(), estoque=estoque)
    assert set(dados.estoque["sku"]) == {"A", "B"}
    rej = [r for r in dados.linhas_rejeitadas if r["planilha"] == "estoque.csv"]
    assert len(rej) == 1 and rej[0]["linha"] == 4 and "estoque_atual" in rej[0]["motivo"]


def test_coluna_obrigatoria_ausente_continua_erro_estrutural_com_nome_real_do_arquivo():
    sem_canal = "data,sku,quantidade,preco_unitario\n2026-10-01,A,1,10\n"
    with pytest.raises(SchemaError, match="relatorio_ml.csv"):
        _carregar(sem_canal, nomes=("relatorio_ml.csv", "estoque.csv", "fornecedores.csv"))
