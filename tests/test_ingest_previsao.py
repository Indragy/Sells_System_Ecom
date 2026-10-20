"""
Testes das colunas/arquivos OPCIONAIS que a previsão de demanda (Fase 2)
lê de src/ingest.py: `em_promocao`/`em_ruptura` em vendas.csv, `categoria`
em estoque.csv e o arquivo promocoes_planejadas.csv.

O ponto central de todos eles: ausentes, nada muda (retrocompatível); com
valor ruim, nunca se inventa um dado nem se derruba a venda da linha.
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from ingest import (  # noqa: E402
    SchemaError,
    carregar_dados,
    identificar_planilha_por_conteudo,
    ler_estoque,
    ler_promocoes_planejadas,
    ler_vendas,
)


def _b(texto: str) -> io.BytesIO:
    return io.BytesIO(texto.encode("utf-8"))


VENDAS_BASE = """data,sku,canal,quantidade,preco_unitario
2026-08-01,SKU001,Mercado Livre,3,10.0
2026-08-02,SKU001,Shopee,2,10.0
"""

ESTOQUE_BASE = """sku,produto,estoque_atual,estoque_minimo,deposito
SKU001,Fone,50,5,Central
"""

FORNECEDORES_BASE = """sku,fornecedor,lead_time_dias,quantidade_minima_pedido,custo_unitario,ativo
SKU001,Forn A,10,10,5.0,True
"""


def test_vendas_sem_colunas_opcionais_nao_ganha_colunas_novas():
    vendas = ler_vendas(_b(VENDAS_BASE))
    assert "em_promocao" not in vendas.columns
    assert "em_ruptura" not in vendas.columns


def test_vendas_com_promocao_e_ruptura_em_portugues_e_sinonimos():
    texto = """data,sku,canal,quantidade,preco_unitario,Promoção,sem_estoque
2026-08-01,SKU001,Mercado Livre,3,10.0,sim,
2026-08-02,SKU001,Shopee,2,10.0,não,
2026-08-03,SKU001,Shopee,0,10.0,,S
"""
    avisos: list[str] = []
    vendas = ler_vendas(_b(texto), avisos)
    assert list(vendas["em_promocao"]) == [True, False, False]
    assert list(vendas["em_ruptura"]) == [False, False, True]
    assert str(vendas["em_promocao"].dtype) == "boolean"
    assert any("interpretada como 'em_promocao'" in a for a in avisos)


def test_valor_de_promocao_nao_reconhecido_vira_na_sem_perder_a_venda():
    texto = """data,sku,canal,quantidade,preco_unitario,em_promocao
2026-08-01,SKU001,Mercado Livre,3,10.0,talvez
2026-08-02,SKU001,Shopee,2,10.0,1
"""
    avisos: list[str] = []
    vendas = ler_vendas(_b(texto), avisos)
    assert len(vendas) == 2  # a venda da linha "talvez" continua valendo
    assert pd.isna(vendas.loc[0, "em_promocao"])
    assert bool(vendas.loc[1, "em_promocao"]) is True
    assert any("1 valor(es) não reconhecido(s)" in a and "em_promocao" in a for a in avisos)


def test_estoque_com_categoria_vazia_vira_na():
    texto = """sku,produto,estoque_atual,estoque_minimo,deposito,Família
SKU001,Fone,50,5,Central,Eletrônicos
SKU002,Cabo,10,5,Central,
"""
    estoque = ler_estoque(_b(texto))
    assert estoque.loc[0, "categoria"] == "Eletrônicos"
    assert pd.isna(estoque.loc[1, "categoria"])


def test_estoque_sem_categoria_nao_ganha_coluna():
    estoque = ler_estoque(_b(ESTOQUE_BASE))
    assert "categoria" not in estoque.columns


def test_promocoes_planejadas_por_sku_e_por_categoria():
    texto = """sku,categoria,data_inicio,data_fim,descricao
SKU001,,2026-11-20,2026-11-30,Black Friday
,Eletrônicos,01/12/2026,12/12/2026,12.12
"""
    promos = ler_promocoes_planejadas(_b(texto))
    assert len(promos) == 2
    assert promos.loc[0, "sku"] == "SKU001" and pd.isna(promos.loc[0, "categoria"])
    assert pd.isna(promos.loc[1, "sku"]) and promos.loc[1, "categoria"] == "Eletrônicos"
    assert promos.loc[1, "data_inicio"] == pd.Timestamp("2026-12-01")  # dd/mm/aaaa
    assert promos.loc[1, "data_fim"] == pd.Timestamp("2026-12-12")


def test_promocoes_planejadas_rejeita_linha_sem_alvo_e_datas_invertidas():
    texto = """sku,categoria,data_inicio,data_fim
,,2026-11-20,2026-11-30
SKU001,,2026-11-30,2026-11-20
SKU002,,2026-11-20,2026-11-20
"""
    rejeicoes: list[dict] = []
    promos = ler_promocoes_planejadas(_b(texto), rejeicoes=rejeicoes)
    assert list(promos["sku"]) == ["SKU002"]  # promoção de um dia só é válida
    motivos = sorted(r["motivo"] for r in rejeicoes)
    assert len(motivos) == 2
    assert any("sem sku nem categoria" in m for m in motivos)
    assert any("anterior a data_inicio" in m for m in motivos)
    assert {r["linha"] for r in rejeicoes} == {2, 3}


def test_promocoes_planejadas_sem_coluna_de_data_e_erro_estrutural():
    with pytest.raises(SchemaError, match="data_fim"):
        ler_promocoes_planejadas(_b("sku,data_inicio\nSKU001,2026-11-20\n"))


def test_promocoes_planejadas_sem_sku_nem_categoria_e_erro_estrutural():
    with pytest.raises(SchemaError, match="'sku' ou 'categoria'"):
        ler_promocoes_planejadas(_b("data_inicio,data_fim\n2026-11-20,2026-11-21\n"))


def test_carregar_dados_sem_promocoes_planejadas_devolve_none():
    dados = carregar_dados(_b(VENDAS_BASE), _b(ESTOQUE_BASE), _b(FORNECEDORES_BASE))
    assert dados.promocoes_planejadas is None


def test_carregar_dados_com_promocoes_planejadas():
    promos = "sku,data_inicio,data_fim\nSKU001,2026-11-20,2026-11-30\n"
    dados = carregar_dados(_b(VENDAS_BASE), _b(ESTOQUE_BASE), _b(FORNECEDORES_BASE), _b(promos))
    assert len(dados.promocoes_planejadas) == 1


def test_colunas_opcionais_nao_mudam_identificacao_por_conteudo():
    # Uma planilha de vendas com só 3 das colunas obrigatórias + as duas
    # opcionais novas não pode passar a ser reconhecida "por causa" delas:
    # o limiar continua contando só as colunas do schema original.
    texto = "data,sku,canal,em_promocao,em_ruptura\n2026-08-01,SKU001,Shopee,1,0\n"
    assert identificar_planilha_por_conteudo("x.csv", texto.encode()) is None
