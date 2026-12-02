"""Métricas e decisões de anúncios em marketplace (Mercado Livre Ads, Shopee Ads).

Funções puras: a IA chama a ferramenta `analisar_anuncios`, nunca faz a conta.
Métrica sem base (ex.: CVR com 0 clique) volta None, nunca um número inventado.

Regra de decisão (declarada ao usuário): o ACOS de equilíbrio é a margem de
contribuição ANTES dos anúncios — acima dele, cada venda via anúncio dá
prejuízo.
- menos de `MIN_CLIQUES` cliques: dados insuficientes (não decidir no escuro);
- ACOS > equilíbrio: pausar (ou baixar o lance) — está pagando para perder;
- ACOS ≤ 70% do equilíbrio: escalar (sobra margem);
- entre os dois: otimizar (título, foto, preço, palavras-chave, lance).
"""

from __future__ import annotations

import csv
import io

MIN_CLIQUES = 100
FAIXA_ESCALAR = 0.7


def _div(a: float, b: float, fator: float = 1.0) -> float | None:
    return None if not b else round(a / b * fator, 4)


def metricas_anuncios(
    *,
    gasto_ads: float,
    receita_ads: float,
    receita_total: float,
    impressoes: float,
    cliques: float,
    pedidos_ads: float,
    pedidos_totais: float,
) -> dict:
    valores = dict(
        gasto_ads=gasto_ads,
        receita_ads=receita_ads,
        receita_total=receita_total,
        impressoes=impressoes,
        cliques=cliques,
        pedidos_ads=pedidos_ads,
        pedidos_totais=pedidos_totais,
    )
    for nome, valor in valores.items():
        if valor is None or valor < 0:
            raise ValueError(f"'{nome}' precisa ser um número maior ou igual a zero.")
    return {
        "acos_percentual": _div(gasto_ads, receita_ads, 100),
        "roas": _div(receita_ads, gasto_ads),
        "tacos_percentual": _div(gasto_ads, receita_total, 100),
        "ctr_percentual": _div(cliques, impressoes, 100),
        "cvr_percentual": _div(pedidos_ads, cliques, 100),
        "cpc": _div(gasto_ads, cliques),
        "ticket_medio": _div(receita_total, pedidos_totais),
        "participacao_ads_percentual": _div(receita_ads, receita_total, 100),
    }


def cac_ltv(
    *,
    gasto_marketing: float,
    clientes_novos: float,
    ticket_medio: float,
    margem_percentual: float,
    compras_por_ano: float,
    anos: float,
) -> dict:
    """CAC = gasto ÷ clientes novos. LTV = ticket × margem × compras/ano × anos
    (lucro de contribuição do cliente na vida útil). LTV/CAC < 3 pede cautela."""
    cac = _div(gasto_marketing, clientes_novos)
    ltv = round(ticket_medio * margem_percentual / 100 * compras_por_ano * anos, 2)
    razao = None if not cac else round(ltv / cac, 2)
    return {
        "cac": cac,
        "ltv": ltv,
        "ltv_cac": razao,
        "leitura": None
        if razao is None
        else ("saudável" if razao >= 3 else "atenção: cada cliente devolve menos de 3x o que custou"),
    }


def decidir_anuncio(
    *, acos_percentual: float | None, margem_antes_ads_percentual: float | None, cliques: float
) -> dict:
    if cliques is None or cliques < MIN_CLIQUES:
        return {
            "acao": "dados_insuficientes",
            "motivo": f"menos de {MIN_CLIQUES} cliques: espere mais dados antes de mexer",
        }
    if margem_antes_ads_percentual is None:
        return {
            "acao": "dados_insuficientes",
            "motivo": "margem antes dos anúncios não informada: sem ela não há ACOS de equilíbrio",
        }
    if acos_percentual is None:
        return {"acao": "dados_insuficientes", "motivo": "sem venda via anúncio ainda: ACOS indefinido"}
    equilibrio = margem_antes_ads_percentual
    if acos_percentual > equilibrio:
        return {
            "acao": "pausar",
            "motivo": (
                f"ACOS {acos_percentual:g}% acima do equilíbrio de {equilibrio:g}%: cada venda via anúncio dá prejuízo"
            ),
            "acos_equilibrio": equilibrio,
        }
    if acos_percentual <= FAIXA_ESCALAR * equilibrio:
        return {
            "acao": "escalar",
            "motivo": (
                f"ACOS {acos_percentual:g}% bem abaixo do equilíbrio de {equilibrio:g}%: "
                "sobra margem para investir mais"
            ),
            "acos_equilibrio": equilibrio,
        }
    return {
        "acao": "otimizar",
        "motivo": (
            f"ACOS {acos_percentual:g}% perto do equilíbrio de {equilibrio:g}%: "
            "melhore conversão, preço ou lance antes de escalar"
        ),
        "acos_equilibrio": equilibrio,
    }


def liberar_recompra(
    *, participacao_ads_percentual: float, acos_percentual: float | None, margem_antes_ads_percentual: float | None
) -> dict:
    """Marketing manda na compra: produto que depende de anúncio deficitário
    não deve ter estoque reposto antes de corrigir o anúncio."""
    if margem_antes_ads_percentual is None or acos_percentual is None:
        return {"liberado": None, "motivo": "faltam ACOS ou margem antes dos anúncios para decidir"}
    deficitario = acos_percentual > margem_antes_ads_percentual
    if deficitario and participacao_ads_percentual >= 50:
        return {
            "liberado": False,
            "motivo": (
                f"{participacao_ads_percentual:g}% das vendas vêm de anúncio com ACOS {acos_percentual:g}% "
                "acima da margem de "
                f"{margem_antes_ads_percentual:g}%: repor estoque agora é comprar prejuízo. Corrija o anúncio primeiro."
            ),
        }
    return {
        "liberado": True,
        "motivo": "anúncio dentro da margem"
        if not deficitario
        else "anúncio deficitário, mas a maior parte das vendas é orgânica",
    }


_NOMES = {
    "anuncio": ("anuncio", "anúncio", "campanha", "ad", "id"),
    "impressoes": ("impressoes", "impressões"),
    "cliques": ("cliques", "clicks"),
    "pedidos": ("pedidos", "vendas", "conversoes", "conversões"),
    "gasto": ("gasto", "investimento", "custo"),
    "receita": ("receita", "faturamento", "receita_ads"),
    "margem_antes_ads": ("margem_antes_ads", "margem", "margem_contribuicao"),
}


def _num(texto) -> float | None:
    if texto is None or str(texto).strip() == "":
        return None
    t = str(texto).strip().replace("R$", "").replace("%", "").replace(" ", "")
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    return float(t)


def analisar_planilha_anuncios(texto: str) -> dict:
    """Lê um relatório de ads colado (CSV com ; ou , ou tabela) e devolve
    métricas e ação por anúncio, com a ordem de prioridade para amanhã."""
    amostra = texto.strip()
    sep = ";" if amostra.count(";") >= amostra.count(",") else ("\t" if "\t" in amostra else ",")
    linhas = list(csv.DictReader(io.StringIO(amostra), delimiter=sep))
    if not linhas:
        raise ValueError("Não encontrei linhas no relatório de anúncios.")
    mapa = {}
    for coluna in linhas[0]:
        chave = (coluna or "").strip().lower()
        for nome, sinonimos in _NOMES.items():
            if chave in sinonimos:
                mapa[nome] = coluna
    if "cliques" not in mapa or "gasto" not in mapa:
        raise ValueError("O relatório precisa ter ao menos as colunas de cliques e gasto.")
    resultado = []
    for linha in linhas[:500]:
        gasto = _num(linha.get(mapa.get("gasto"))) or 0.0
        receita = _num(linha.get(mapa.get("receita"))) if "receita" in mapa else None
        cliques = _num(linha.get(mapa["cliques"])) or 0.0
        pedidos = _num(linha.get(mapa.get("pedidos"))) if "pedidos" in mapa else None
        margem = _num(linha.get(mapa.get("margem_antes_ads"))) if "margem_antes_ads" in mapa else None
        acos = _div(gasto, receita, 100) if receita else None
        decisao = decidir_anuncio(acos_percentual=acos, margem_antes_ads_percentual=margem, cliques=cliques)
        resultado.append(
            {
                "anuncio": linha.get(mapa.get("anuncio"), "") if "anuncio" in mapa else "",
                "gasto": gasto,
                "receita": receita,
                "acos_percentual": acos,
                "roas": _div(receita or 0, gasto),
                "cvr_percentual": _div(pedidos or 0, cliques, 100) if pedidos is not None else None,
                **decisao,
            }
        )
    ordem = {"pausar": 0, "escalar": 1, "otimizar": 2, "dados_insuficientes": 3}
    prioridade = sorted(resultado, key=lambda r: (ordem[r["acao"]], -(r["gasto"] or 0)))
    return {
        "anuncios": resultado,
        "prioridade_amanha": [f"{r['anuncio']}: {r['acao']} — {r['motivo']}" for r in prioridade],
        "premissas": [
            "ACOS = gasto ÷ receita do anúncio",
            "ACOS de equilíbrio = margem de contribuição antes dos anúncios",
            f"escalar se ACOS ≤ {int(FAIXA_ESCALAR * 100)}% do equilíbrio; pausar se acima; otimizar entre os dois",
            f"menos de {MIN_CLIQUES} cliques: dados insuficientes",
        ],
    }
