"""
Exportação do plano de compras e de outros documentos em PDF, XLSX e CSV —
além do HTML já gerado no navegador (ver `public/index.html`, `downloadDoc`).

Nenhum cálculo vive aqui: este módulo só reformata dados/markdown que
`analysis.py`/`ai_report.py` já produziram.

Dependência nova: `reportlab` (licença BSD, permissiva — não é copyleft),
usada só para gerar PDF via `platypus` (Paragraph/Table/SimpleDocTemplate).
`openpyxl` (XLSX) já era dependência existente, usada antes só para leitura
de planilhas anexadas no chat (ver `ingest.py`).
"""

from __future__ import annotations

import re
import xml.sax.saxutils as saxutils
from io import BytesIO

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

_PADRAO_BOLD = re.compile(r"\*\*(.+?)\*\*")


def _inline_para_reportlab(texto: str) -> str:
    """Escapa caracteres especiais de XML e converte **negrito** (o único
    estilo inline usado pelos documentos deste sistema) para a marcação
    <b>...</b> que `reportlab.Paragraph` entende."""
    texto = saxutils.escape(texto)
    return _PADRAO_BOLD.sub(r"<b>\1</b>", texto)


def gerar_pdf_documento(nome: str, conteudo_markdown: str) -> bytes:
    """Converte para PDF o subconjunto de markdown que `ai_report.py` usa
    para montar seus documentos: `#`/`##` para títulos, `**negrito**`,
    tabelas com `|`, listas com `-`, linhas em branco e texto entre `_..._`
    (itálico). NÃO é um parser de markdown genérico — é dedicado a esse
    subconjunto controlado, o único que os geradores de documento deste
    sistema produzem.
    """
    estilos = getSampleStyleSheet()
    estilo_celula = ParagraphStyle("CelulaTabela", parent=estilos["Normal"], fontSize=8, leading=10)

    flowables: list = []
    linhas_tabela: list[list] = []

    def _fechar_tabela() -> None:
        if not linhas_tabela:
            return
        tabela = Table(linhas_tabela, hAlign="LEFT", repeatRows=1)
        tabela.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#145f59")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#dce4df")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        flowables.append(tabela)
        flowables.append(Spacer(1, 10))
        linhas_tabela.clear()

    for linha_bruta in conteudo_markdown.splitlines():
        linha = linha_bruta.rstrip()

        if linha.startswith("|"):
            celulas = [c.strip() for c in linha.strip("|").split("|")]
            if all(set(c) <= {"-", ":", ""} for c in celulas):
                continue  # linha separadora "|---|---|", não é dado
            linhas_tabela.append([Paragraph(_inline_para_reportlab(c), estilo_celula) for c in celulas])
            continue

        _fechar_tabela()

        if not linha:
            flowables.append(Spacer(1, 6))
        elif linha.startswith("# "):
            flowables.append(Paragraph(_inline_para_reportlab(linha[2:]), estilos["Title"]))
        elif linha.startswith("## "):
            flowables.append(Paragraph(_inline_para_reportlab(linha[3:]), estilos["Heading2"]))
        elif linha.startswith("- "):
            flowables.append(Paragraph("•&nbsp;" + _inline_para_reportlab(linha[2:]), estilos["Normal"]))
        elif len(linha) > 1 and linha.startswith("_") and linha.endswith("_"):
            flowables.append(Paragraph(f"<i>{_inline_para_reportlab(linha[1:-1])}</i>", estilos["Italic"]))
        else:
            flowables.append(Paragraph(_inline_para_reportlab(linha), estilos["Normal"]))

    _fechar_tabela()

    buffer = BytesIO()
    SimpleDocTemplate(buffer, pagesize=A4, title=nome).build(flowables)
    return buffer.getvalue()


_INICIO_DE_FORMULA = ("=", "+", "-", "@", "\t", "\r")


def _sem_formula(df: pd.DataFrame) -> pd.DataFrame:
    """Texto que começa com =, +, -, @ vira fórmula ao abrir no Excel (um nome
    de produto "=HYPERLINK(...)" executaria). Prefixa com apóstrofo, que o
    Excel mostra como texto (auditoria independente de 10/11/2026)."""
    df = df.copy()
    for coluna in df.columns:
        if not pd.api.types.is_numeric_dtype(df[coluna]):
            df[coluna] = df[coluna].map(
                lambda v: "'" + v if isinstance(v, str) and v.startswith(_INICIO_DE_FORMULA) else v
            )
    df.columns = ["'" + c if isinstance(c, str) and c.startswith(_INICIO_DE_FORMULA) else c for c in df.columns]
    return df


def _preparar_skus_para_planilha(skus: list[dict]) -> pd.DataFrame:
    """Remove campos não-escalares (ex.: `comparativo_fornecedores`, uma
    lista de dicts por SKU) antes de montar a planilha — Excel/CSV não
    representam isso de forma útil numa célula."""
    linhas = [{chave: valor for chave, valor in sku.items() if not isinstance(valor, (list, dict))} for sku in skus]
    return _sem_formula(pd.DataFrame(linhas))


def gerar_csv_plano_compras(payload: dict) -> bytes:
    """CSV do plano de compras (uma linha por SKU), a partir do mesmo
    payload que `ai_report._construir_doc_compras` usa. Codificação
    utf-8-sig (com BOM) para abrir com os acentos corretos no Excel do
    Windows."""
    df = _preparar_skus_para_planilha(payload.get("skus") or [])
    return df.to_csv(index=False).encode("utf-8-sig")


def gerar_xlsx_plano_compras(payload: dict) -> bytes:
    """Workbook .xlsx com 2 abas: "Plano de Compras" (uma linha por SKU,
    filtrável/ordenável no Excel) e "Resumo Financeiro" (os indicadores de
    `analysis.calcular_indicadores_financeiros`)."""
    df_skus = _preparar_skus_para_planilha(payload.get("skus") or [])
    financeiro = payload.get("financeiro") or {}
    df_financeiro = _sem_formula(pd.DataFrame(list(financeiro.items()), columns=["indicador", "valor"]))

    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df_skus.to_excel(writer, sheet_name="Plano de Compras", index=False)
        df_financeiro.to_excel(writer, sheet_name="Resumo Financeiro", index=False)
    return buffer.getvalue()


def gerar_csv_backtest_comparativo(payload: dict) -> bytes:
    """CSV do backtest comparativo (Parte 2 da Fase 2), uma linha por SKU —
    baseline (média móvel) x novo (previsão), a partir do mesmo payload que
    `ai_report._construir_doc_backtest_comparativo` usa."""
    df = _sem_formula(pd.DataFrame(payload.get("por_sku") or []))
    return df.to_csv(index=False).encode("utf-8-sig")


def gerar_xlsx_backtest_comparativo(payload: dict) -> bytes:
    """Workbook .xlsx com 3 abas: "Por SKU", "Por Categoria" e "Totais"
    (baseline x novo, mesmos números do documento em markdown — nunca
    recalculados aqui)."""
    df_sku = _sem_formula(pd.DataFrame(payload.get("por_sku") or []))
    df_categoria = _sem_formula(pd.DataFrame(payload.get("por_categoria") or []))
    totais = payload.get("totais") or {}
    df_totais = _sem_formula(pd.DataFrame(list(totais.items()), columns=["indicador", "valor"]))

    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df_sku.to_excel(writer, sheet_name="Por SKU", index=False)
        df_categoria.to_excel(writer, sheet_name="Por Categoria", index=False)
        df_totais.to_excel(writer, sheet_name="Totais", index=False)
    return buffer.getvalue()
