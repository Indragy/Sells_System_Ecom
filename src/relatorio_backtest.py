"""
Relatório do backtest comparativo (baseline × previsão) em HTML
autocontido, XLSX e CSV, a partir de `backtest.ResultadoComparacao`.

Só formata: nenhum número é calculado aqui além de escolher o que mostrar.
Premissas sempre junto dos números, e os casos em que a previsão PIOROU
sempre listados explicitamente.
"""
from __future__ import annotations

import html
from io import BytesIO

import pandas as pd

from backtest import ResultadoComparacao

# (rótulo, coluna-base sem sufixo, formato, menor_é_melhor)
METRICAS = [
    ("WAPE (erro de previsão)", "wape", "pct", True),
    ("Viés (+ superestima)", "vies", "pct_sinal", None),
    ("Dias de ruptura (SKU × dia)", "dias_ruptura", "int", True),
    ("Unidades não atendidas", "unidades_perdidas", "int", True),
    ("Margem perdida (venda perdida)", "venda_perdida_reais", "brl", True),
    ("Faturamento perdido", "faturamento_perdido_reais", "brl", True),
    ("Capital imobilizado médio", "capital_imobilizado_medio_reais", "brl", True),
    ("Excesso médio (acima de 60 dias)", "excesso_medio_reais", "brl", True),
    ("Custo do capital imobilizado", "custo_capital_reais", "brl", True),
    ("CUSTO TOTAL (decide a aprovação)", "custo_total_reais", "brl", True),
]


def _fmt(valor, formato: str) -> str:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return "—"
    if formato == "pct":
        return f"{valor * 100:.1f}%".replace(".", ",")
    if formato == "pct_sinal":
        return f"{valor * 100:+.1f}%".replace(".", ",")
    if formato == "int":
        return f"{valor:,.0f}".replace(",", ".")
    texto = f"{abs(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("−R$ " if valor < 0 else "R$ ") + texto


def tabela_resumo(resultado: ResultadoComparacao) -> pd.DataFrame:
    """Uma linha por métrica: baseline, previsão e diferença (baseline −
    previsão; positivo = a previsão evitou/economizou)."""
    t = resultado.total
    linhas = []
    for rotulo, coluna, formato, menor_melhor in METRICAS:
        b, p = t.get(f"{coluna}_baseline"), t.get(f"{coluna}_previsao")
        diferenca = None if b is None or p is None or pd.isna(b) or pd.isna(p) else b - p
        if formato == "pct_sinal" and diferenca is not None:
            diferenca = abs(b) - abs(p)  # quanto o viés ficou mais perto de zero
        linhas.append({"metrica": rotulo, "baseline": b, "previsao": p, "diferenca_a_favor_da_previsao": diferenca,
                       "formato": formato})
    return pd.DataFrame(linhas)


_CSS = """
:root{--bg:#fff;--fg:#1d1d1f;--muted:#6b6b70;--line:#e3e3e8;--ok:#0a7a3d;--bad:#b3261e;--card:#f6f6f8}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#141416;--fg:#ececf1;--muted:#a0a0a8;--line:#2c2c31;--ok:#4cc38a;--bad:#ff6b5e;--card:#1c1c20}}
body{background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;padding:24px 16px}
main{max-width:1100px;margin:0 auto}h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:32px 0 8px}
.muted{color:var(--muted)}.card{background:var(--card);border-radius:10px;padding:16px;margin:16px 0}
.veredito{font-size:18px;font-weight:600}.ok{color:var(--ok)}.bad{color:var(--bad)}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px}
th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:right;white-space:nowrap}
th:first-child,td:first-child{text-align:left}th{font-weight:600;color:var(--muted)}
tr.total td{font-weight:600}li{margin:4px 0}
"""


def _tabela_html(df: pd.DataFrame, colunas: list[tuple[str, str, str]]) -> str:
    """`colunas`: (coluna, cabeçalho, formato) — formato "texto" ou de `_fmt`."""
    cab = "".join(f"<th>{html.escape(t)}</th>" for _, t, _ in colunas)
    corpo = []
    for _, linha in df.iterrows():
        celulas = []
        for coluna, _, formato in colunas:
            valor = linha.get(coluna)
            texto = html.escape(str(valor)) if formato == "texto" else _fmt(valor, formato)
            classe = ""
            if formato == "brl" and coluna.endswith(("_reais", "evitada_reais")) and "ganho" in coluna and valor is not None:
                classe = " class='ok'" if valor > 0 else " class='bad'" if valor < 0 else ""
            celulas.append(f"<td{classe}>{texto}</td>")
        corpo.append("<tr>" + "".join(celulas) + "</tr>")
    return f"<div class='scroll'><table><thead><tr>{cab}</tr></thead><tbody>{''.join(corpo)}</tbody></table></div>"


COLUNAS_DETALHE = [
    ("wape_baseline", "WAPE base", "pct"),
    ("wape_previsao", "WAPE prev.", "pct"),
    ("dias_ruptura_baseline", "Rupt. base", "int"),
    ("dias_ruptura_previsao", "Rupt. prev.", "int"),
    ("venda_perdida_evitada_reais", "Margem perdida evitada", "brl"),
    ("capital_liberado_reais", "Capital liberado", "brl"),
    ("excesso_evitado_reais", "Excesso evitado", "brl"),
    ("ganho_total_reais", "Ganho total", "brl"),
]


def gerar_html(resultado: ResultadoComparacao, titulo: str = "Backtest — baseline × previsão") -> str:
    t = resultado.total
    resumo = tabela_resumo(resultado)
    ganho = t["ganho_total_reais"]
    if resultado.aprovado:
        veredito = (f"<p class='veredito ok'>APROVADA — a previsão reduziu o custo total em {_fmt(ganho, 'brl')} "
                    "em relação à média móvel.</p>")
    else:
        veredito = (f"<p class='veredito bad'>REPROVADA — a previsão não superou a média móvel na métrica de "
                    f"negócio (diferença no custo total: {_fmt(ganho, 'brl')}).</p>")

    linhas_resumo = "".join(
        f"<tr{' class=total' if r.metrica.startswith('CUSTO TOTAL') else ''}><td>{html.escape(r.metrica)}</td>"
        f"<td>{_fmt(r.baseline, r.formato)}</td><td>{_fmt(r.previsao, r.formato)}</td>"
        f"<td>{_fmt(r.diferenca_a_favor_da_previsao, r.formato if r.formato != 'pct_sinal' else 'pct')}</td></tr>"
        for r in resumo.itertuples()
    )
    tabela_resumo_html = (
        "<div class='scroll'><table><thead><tr><th>Métrica</th><th>Baseline (média móvel)</th><th>Previsão</th>"
        "<th>A favor da previsão</th></tr></thead><tbody>" + linhas_resumo + "</tbody></table></div>"
    )

    categorias = resultado.por_categoria.sort_values("ganho_total_reais")
    piorou = resultado.por_sku[resultado.por_sku["piorou"]].sort_values("ganho_total_reais")
    melhorou = resultado.por_sku[resultado.por_sku["ganho_total_reais"] > 0.005].sort_values(
        "ganho_total_reais", ascending=False
    ).head(10)
    col_sku = [("sku", "SKU", "texto"), ("categoria", "Categoria", "texto"), ("confianca_previsao", "Confiança", "texto")]
    col_cat = [("grupo", "Categoria", "texto"), ("n_skus", "SKUs", "int"), ("n_skus_piorou", "Piorou", "int")]

    if piorou.empty:
        secao_piorou = "<p>Em nenhum SKU a previsão teve custo total maior que a média móvel.</p>"
    else:
        secao_piorou = (
            f"<p>{len(piorou)} de {len(resultado.por_sku)} SKUs tiveram custo total MAIOR com a previsão "
            f"(perda somada: {_fmt(piorou['ganho_total_reais'].sum(), 'brl')}). Do pior para o menos pior:</p>"
            + _tabela_html(piorou, col_sku + COLUNAS_DETALHE)
        )

    premissas = "".join(f"<li>{html.escape(p)}</li>" for p in resultado.premissas)
    origens = ", ".join(o.date().strftime("%d/%m/%Y") for o in resultado.origens)
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(titulo)}</title><style>{_CSS}</style></head>
<body><main>
<h1>{html.escape(titulo)}</h1>
<p class="muted">Período avaliado: {resultado.inicio.date().strftime('%d/%m/%Y')} a
{(resultado.fim - pd.Timedelta(days=1)).date().strftime('%d/%m/%Y')} · {len(resultado.origens)} origens ({origens}) ·
{t['n_skus']} SKUs · demanda real no período: {_fmt(t['demanda_real'], 'int')} unidades</p>
<div class="card">{veredito}
<p>A previsão melhorou {t['n_skus_melhorou']} SKUs e piorou {t['n_skus_piorou']}. Dias de ruptura evitados:
{_fmt(t['dias_ruptura_evitados'], 'int')} · margem perdida evitada: {_fmt(t['venda_perdida_evitada_reais'], 'brl')} ·
capital imobilizado liberado: {_fmt(t['capital_liberado_reais'], 'brl')} · excesso evitado:
{_fmt(t['excesso_evitado_reais'], 'brl')}.</p></div>
<h2>Resumo</h2>{tabela_resumo_html}
<h2>Por categoria</h2>{_tabela_html(categorias, col_cat + COLUNAS_DETALHE)}
<h2>Onde a previsão piorou</h2>{secao_piorou}
<h2>Maiores ganhos (até 10 SKUs)</h2>{_tabela_html(melhorou, col_sku + COLUNAS_DETALHE) if not melhorou.empty else '<p>Nenhum.</p>'}
<h2>Premissas</h2><ul>{premissas}</ul>
<p class="muted">Números calculados em Python (src/backtest.py). Nenhum valor foi estimado por IA.</p>
</main></body></html>"""


def gerar_xlsx(resultado: ResultadoComparacao) -> bytes:
    """Abas: Resumo (com o veredito), Por categoria, Por SKU, Piorou, Premissas."""
    resumo = tabela_resumo(resultado).drop(columns="formato")
    veredito = pd.DataFrame(
        [{"metrica": "VEREDITO", "baseline": None, "previsao": "APROVADA" if resultado.aprovado else "REPROVADA",
          "diferenca_a_favor_da_previsao": resultado.total["ganho_total_reais"]}]
    )
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as escritor:
        pd.concat([veredito, resumo], ignore_index=True).to_excel(escritor, sheet_name="Resumo", index=False)
        resultado.por_categoria.to_excel(escritor, sheet_name="Por categoria", index=False)
        resultado.por_sku.to_excel(escritor, sheet_name="Por SKU", index=False)
        resultado.por_sku[resultado.por_sku["piorou"]].sort_values("ganho_total_reais").to_excel(
            escritor, sheet_name="Piorou", index=False
        )
        pd.DataFrame({"premissa": resultado.premissas}).to_excel(escritor, sheet_name="Premissas", index=False)
    return buffer.getvalue()


def gerar_csv(resultado: ResultadoComparacao) -> bytes:
    """Por SKU (uma linha cada), utf-8 com BOM para abrir certo no Excel."""
    return resultado.por_sku.to_csv(index=False).encode("utf-8-sig")
