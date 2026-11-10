"""Testes para src/exportacao.py: CSV/XLSX reabrem com os mesmos dados do
payload de entrada, e o PDF gerado é um arquivo válido para um documento
real já produzido por ai_report._construir_doc_compras."""
from __future__ import annotations

import io
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from ai_report import _construir_doc_compras  # noqa: E402
from exportacao import gerar_csv_plano_compras, gerar_pdf_documento, gerar_xlsx_plano_compras  # noqa: E402

_PAYLOAD_EXEMPLO = {
    "data_referencia": "2026-10-19",
    "skus": [
        {
            "sku": "SKU001",
            "produto": "Fone Bluetooth",
            "urgencia": "Crítico",
            "quantidade_sugerida": 50,
            "custo_estimado_compra": 1250.0,
            "fornecedor_recomendado": "Fornecedor XPTO",
            "data_estimada_ruptura": "2026-10-25",
            "cobertura_dias": 3.0,
            "lead_time_dias": 10,
            "estoque_atual": 5,
            "valor_em_estoque_reais": 125.0,
            "valor_em_excesso_reais": 0.0,
            "comparativo_fornecedores": [{"fornecedor": "F1", "custo_unitario": 25.0}],
        },
        {
            "sku": "SKU002",
            "produto": "Carregador USB-C",
            "urgencia": "Excesso",
            "quantidade_sugerida": 0,
            "custo_estimado_compra": 0.0,
            "estoque_atual": 300,
            "valor_em_estoque_reais": 900.0,
            "valor_em_excesso_reais": 900.0,
        },
    ],
    "financeiro": {
        "faturamento_total_periodo": 10000.0,
        "custo_total_compras_sugeridas": 1250.0,
        "capital_total_imobilizado_reais": 1025.0,
        "capital_em_excesso_reais": 900.0,
        "classificacao_saude_compra": "saudavel",
    },
    "linhas_rejeitadas": [],
}


def test_gerar_csv_plano_compras_reabre_com_os_mesmos_skus():
    conteudo = gerar_csv_plano_compras(_PAYLOAD_EXEMPLO)
    df = pd.read_csv(io.BytesIO(conteudo), encoding="utf-8-sig")

    assert sorted(df["sku"]) == ["SKU001", "SKU002"]
    assert df.loc[df["sku"] == "SKU001", "estoque_atual"].iloc[0] == 5
    # campo não-escalar (lista de dicts) não quebra a geração nem aparece na planilha
    assert "comparativo_fornecedores" not in df.columns


def test_gerar_xlsx_plano_compras_tem_as_2_abas_com_os_dados_certos():
    conteudo = gerar_xlsx_plano_compras(_PAYLOAD_EXEMPLO)
    planilhas = pd.read_excel(io.BytesIO(conteudo), sheet_name=None)

    assert set(planilhas.keys()) == {"Plano de Compras", "Resumo Financeiro"}
    df_skus = planilhas["Plano de Compras"]
    assert sorted(df_skus["sku"]) == ["SKU001", "SKU002"]

    df_financeiro = planilhas["Resumo Financeiro"]
    linha = df_financeiro.set_index("indicador")["valor"]
    assert linha["capital_em_excesso_reais"] == 900.0


def test_gerar_csv_e_xlsx_com_payload_sem_skus_nao_quebram():
    payload_vazio = {"skus": [], "financeiro": {}}
    assert gerar_csv_plano_compras(payload_vazio) is not None
    assert gerar_xlsx_plano_compras(payload_vazio) is not None


def test_gerar_pdf_documento_produz_um_pdf_valido_para_documento_real():
    markdown = _construir_doc_compras(_PAYLOAD_EXEMPLO)
    conteudo = gerar_pdf_documento("plano_de_compras.pdf", markdown)

    assert conteudo.startswith(b"%PDF")
    assert conteudo.rstrip().endswith(b"%%EOF")
    assert len(conteudo) > 500  # não é um PDF vazio/truncado


def test_gerar_pdf_documento_escapa_caracteres_especiais_sem_quebrar():
    markdown = "# Título & Teste\n\n- item com <tag> e & comercial\n\n| A & B | C |\n|---|---|\n| x<y | z |\n"
    conteudo = gerar_pdf_documento("teste.pdf", markdown)
    assert conteudo.startswith(b"%PDF")


def test_nome_de_produto_comecando_com_igual_nao_vira_formula():
    import io

    import openpyxl

    from exportacao import gerar_csv_plano_compras, gerar_xlsx_plano_compras

    payload = {"skus": [{"sku": "A", "produto": '=HYPERLINK("http://x","clique")', "fornecedor_recomendado": "@SUM(1)"}]}
    wb = openpyxl.load_workbook(io.BytesIO(gerar_xlsx_plano_compras(payload)))
    valores = [c.value for c in wb["Plano de Compras"][2]]
    assert all(not (isinstance(v, str) and v.startswith(("=", "@"))) for v in valores)
    assert "'=HYPERLINK" in gerar_csv_plano_compras(payload).decode("utf-8-sig")
