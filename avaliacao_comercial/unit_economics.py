"""Economia da assinatura do Alfred. Edite PREMISSAS e rode: gera 03_unit_economics.csv.

Classificação de cada premissa: DADO (medido/lido, com fonte) ou HIPÓTESE (a validar).
Tokens: estimados por caracteres ÷ 3,5 a partir dos prompts medidos na auditoria
(auditoria_100usuarios/logs/stub_chamadas.jsonl) — não há chamada real à IA medida.
"""

from __future__ import annotations

import csv
from pathlib import Path

PREMISSAS = {
    # --- IA (Sonnet 5, modelo padrão: src/config_ia.py:16) ---
    "preco_entrada_usd_mtok": (2.00, "DADO: referência oficial Anthropic, cache 03/11/2026 (skill claude-api)"),
    "preco_saida_usd_mtok": (10.00, "DADO: idem"),
    "chars_fixos_por_chamada": (23_761, "DADO: system 14.799 + ferramentas 8.962 caracteres, medidos"),
    "chars_por_sku_no_prompt": (3_783, "DADO: 68.101 caracteres ÷ 18 SKUs, medido"),
    "chars_por_token": (3.5, "HIPÓTESE: média para JSON em português; medir com count_tokens"),
    "tokens_saida_por_chamada": (800, "HIPÓTESE: teto é 1.500 (ia_prompts.py:12)"),
    "chamadas_por_mensagem": (1.5, "HIPÓTESE: até 4 rodadas de ferramenta por mensagem (ia_prompts.py:377)"),
    "tokens_entrada_pos_correcao": (
        19_000,
        "MEDIDO 09/12/2026: 53,7 mil caracteres por chamada (resumo 35,4 mil, constante de 150 a 3.000 SKUs; "
        "prompt de sistema 12,8 mil; ferramentas 5,5 mil) / 3,5 = 15,3 mil tokens + ~4 mil de histórico. "
        "A conversão chars->tokens segue HIPÓTESE até medir com count_tokens",
    ),
    "usd_brl": (5.50, "HIPÓTESE: câmbio; atualizar"),
    "teto_ia_usd_dia": (2.00, "DADO: cota_ia.py (padrão sem teto por plano)"),
    "teto_ia_usd_dia_essencial": (
        0.40,
        "PROPOSTA: ALFRED_TETO_IA_POR_PRICE; ~5 mensagens/dia a US$ 0,07 e margem positiva no pior caso",
    ),
    "teto_ia_usd_dia_pro": (1.50, "PROPOSTA: ALFRED_TETO_IA_POR_PRICE; ~20 mensagens/dia"),
    "dias_uso_mes": (22, "HIPÓTESE: dias úteis com uso"),
    # --- pagamento ---
    "stripe_pct": (
        0.0399,
        "DADO (terceiros, 2026): 3,99% + R$ 0,39 cartão nacional — abacatepay.com/blog/taxas-da-stripe; confirmar em stripe.com/br/pricing",
    ),
    "stripe_fixo_brl": (0.39, "DADO (terceiros, 2026): idem"),
    # --- infraestrutura fixa mensal (USD) ---
    "vercel_usd": (20.0, "DADO: Pro US$ 20/assento com US$ 20 de crédito de uso — vercel.com/pricing (07/12/2026)"),
    "supabase_usd": (25.0, "DADO: Pro a partir de US$ 25/mês por organização — supabase.com/pricing (07/12/2026)"),
    "upstash_usd_100k_cmd": (
        0.20,
        "DADO: pay as you go US$ 0,20/100 mil comandos — upstash.com/pricing/redis (07/12/2026)",
    ),
    "outras_ferramentas_brl": (150.0, "HIPÓTESE: domínio, e-mail transacional, Sentry no plano gratuito, backups"),
    "pro_labore_brl": (0.0, "HIPÓTESE: fundador bootstrapando sem retirada; editar para testar"),
    # --- comerciais (todas HIPÓTESE) ---
    "cac_brl_essencial": (300.0, "HIPÓTESE"),
    "cac_brl_pro": (1500.0, "HIPÓTESE"),
    "churn_mensal_essencial": (0.06, "HIPÓTESE"),
    "churn_mensal_pro": (0.035, "HIPÓTESE"),
    "suporte_brl_essencial": (15.0, "HIPÓTESE: ~20 min/mês a R$ 45/h"),
    "suporte_brl_pro": (60.0, "HIPÓTESE: ~1h20/mês"),
}

PLANOS = [
    # nome, preço R$/mês, SKUs típicos, mensagens/dia, chave CAC, churn, suporte, chave do teto de IA
    ("Essencial", 97.0, 100, 5, "cac_brl_essencial", "churn_mensal_essencial", "suporte_brl_essencial",
     "teto_ia_usd_dia_essencial"),
    ("Pro", 497.0, 800, 10, "cac_brl_pro", "churn_mensal_pro", "suporte_brl_pro", "teto_ia_usd_dia_pro"),
]


def p(chave):
    return PREMISSAS[chave][0]


def custo_mensagem_usd(skus: int, pos_correcao: bool) -> float:
    tokens_in = (
        p("tokens_entrada_pos_correcao")
        if pos_correcao
        else (p("chars_fixos_por_chamada") + skus * p("chars_por_sku_no_prompt")) / p("chars_por_token")
    )
    if not pos_correcao and tokens_in > 1_000_000:
        return float("nan")  # não cabe na janela: a IA falha e o Alfred responde sem IA
    por_chamada = tokens_in / 1e6 * p("preco_entrada_usd_mtok") + p("tokens_saida_por_chamada") / 1e6 * p(
        "preco_saida_usd_mtok"
    )
    return por_chamada * p("chamadas_por_mensagem")


def linha(plano, cenario, mult_ia=1.0, mult_churn=1.0, mult_cac=1.0, pior_caso=False):
    nome, preco, skus, msgs, k_cac, k_churn, k_sup, k_teto = plano
    pos = cenario == "apos_correcao_prompt"
    msg = custo_mensagem_usd(skus, pos)
    # Antes da etapa 3 o teto era um só (US$ 2/dia); depois, um por plano.
    teto = p(k_teto) if pos else p("teto_ia_usd_dia")
    ia_mes_usd = teto * 30 if pior_caso else min(msg * msgs * mult_ia, teto) * p("dias_uso_mes")
    ia_brl = ia_mes_usd * p("usd_brl")
    stripe = preco * p("stripe_pct") + p("stripe_fixo_brl")
    infra_var_brl = 3.0  # HIPÓTESE: banco/redis/funções variáveis por conta
    custo = ia_brl + stripe + p(k_sup) + infra_var_brl
    margem = preco - custo
    churn = p(k_churn) * mult_churn
    cac = p(k_cac) * mult_cac
    ltv = margem / churn if churn else float("nan")
    return {
        "plano": nome,
        "cenario": cenario + (" | pior caso (teto de IA todo dia)" if pior_caso else ""),
        "sensibilidade": f"IA x{mult_ia} churn x{mult_churn} CAC x{mult_cac}",
        "preco_brl": preco,
        "custo_ia_msg_usd": round(msg, 3) if msg == msg else "não cabe (IA falha)",
        "ia_brl_mes": round(ia_brl, 2),
        "stripe_brl": round(stripe, 2),
        "suporte_brl": p(k_sup),
        "margem_bruta_brl": round(margem, 2),
        "margem_bruta_pct": round(100 * margem / preco, 1),
        "churn_mensal": churn,
        "ltv_brl": round(ltv, 0),
        "cac_brl": cac,
        "ltv_cac": round(ltv / cac, 2),
        "payback_meses": round(cac / margem, 1) if margem > 0 else "nunca",
    }


def main() -> None:
    linhas = []
    for plano in PLANOS:
        for cen in ("atual_prompt_inteiro", "apos_correcao_prompt"):
            linhas.append(linha(plano, cen))
            linhas.append(linha(plano, cen, pior_caso=True))
        for m in ({"mult_ia": 2}, {"mult_churn": 2}, {"mult_cac": 2}):
            linhas.append(linha(plano, "apos_correcao_prompt", **m))
    fixo_brl = (p("vercel_usd") + p("supabase_usd")) * p("usd_brl") + p("outras_ferramentas_brl") + p("pro_labore_brl")
    saida = Path(__file__).parent / "03_unit_economics.csv"
    with saida.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    for l in linhas:
        print(l)
    m_ess = next(
        l
        for l in linhas
        if l["plano"] == "Essencial"
        and l["cenario"] == "apos_correcao_prompt"
        and l["sensibilidade"].startswith("IA x1.0 churn x1.0")
    )["margem_bruta_brl"]
    print(
        f"custo fixo mensal: R$ {fixo_brl:.0f}; ponto de equilíbrio só com Essencial pós-correção: {fixo_brl / m_ess:.1f} assinantes"
    )
    exposicao = {n: n * p("teto_ia_usd_dia") * 30 * p("usd_brl") for n in (100, 1000, 3000)}
    print("exposição máxima de IA/mês, teto único antigo:", {k: f"R$ {v:,.0f}" for k, v in exposicao.items()})
    exposicao = {n: n * p("teto_ia_usd_dia_essencial") * 30 * p("usd_brl") for n in (100, 1000, 3000)}
    print("exposição máxima de IA/mês, só Essencial com teto por plano:", {k: f"R$ {v:,.0f}" for k, v in exposicao.items()})
    print("teto global (ALFRED_TETO_CUSTO_IA_GLOBAL_DIA_USD, padrão US$ 30) segura o total em R$",
          f"{30 * 30 * p('usd_brl'):,.0f}/mês até ser ajustado")
    with (Path(__file__).parent / "03_premissas.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["premissa", "valor", "tipo_e_fonte"])
        for k, (v, fonte) in PREMISSAS.items():
            w.writerow([k, v, fonte])


if __name__ == "__main__":
    main()
