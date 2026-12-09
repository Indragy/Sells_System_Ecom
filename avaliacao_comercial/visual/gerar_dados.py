"""Consolida os dados da avaliação comercial em visual/dados/*.csv.

Lê o que já existe (relatórios 00-07, logs/backtest_previsao.json,
03_unit_economics.csv, carga medida em visual/carga/) e escreve um CSV por
tema. Toda linha tem `origem`:
  MEDIDO   rodado e medido (por mim ou na auditoria, com data)
  LIDO     tirado do código, da configuração ou de um relatório
  SIMULADO saída de dado sintético
  HIPOTESE premissa (editar aqui; o gráfico se atualiza ao rodar de novo)
NAO_VERIFICADO entra como valor vazio, nunca estimado.

Uso: python avaliacao_comercial/visual/gerar_dados.py
"""

from __future__ import annotations

import csv
import json
from datetime import date, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
AVAL = AQUI.parent
RAIZ = AVAL.parent
DADOS = AQUI / "dados"
DATA_AVALIACAO = "07/12/2026"  # data dos relatórios 00-07 (commit 68f317d)
HOJE = "09/12/2026"


def gravar(nome: str, linhas: list[dict]) -> None:
    DADOS.mkdir(exist_ok=True)
    with (DADOS / nome).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0].keys()))
        w.writeheader()
        w.writerows(linhas)
    print(f"{nome}: {len(linhas)} linhas")


# ------------------------------------------------------------------ 1. pilares
# Notas dos pilares: LIDAS de 01_analise_4_pilares.md. Os subcritérios não têm
# nota no relatório, só status; a nota deles é a regra HIPOTESE abaixo.
NOTA_STATUS = {"FUNCIONA": 10, "PARCIAL": 5, "FALHA": 0, "NAO_ENCONTRADO": 0}
META_VENDA = 7  # HIPOTESE: nota mínima por pilar para vender (não está nos relatórios)
SUB = {
    "Aprendizado": [
        ("Demanda base (média aparada)", "FUNCIONA", "forecast.py:194-205"),
        ("Tendência sem teste de significância", "PARCIAL", "forecast.py:208-240"),
        ("Sazonalidade anual (nunca entra na compra)", "FALHA", "forecast.py:49, :713-715"),
        ("Datas comerciais só com 'hoje' na janela", "PARCIAL", "forecast.py:375-388"),
        ("Venda intermitente (Croston SBA)", "FUNCIONA", "forecast.py:456-500"),
        ("Feedback muda a próxima recomendação", "NAO_ENCONTRADO", "01_analise_4_pilares.md §1.1"),
        ("Backtest automático por cliente", "PARCIAL", "rotas/analises.py:132"),
    ],
    "Orquestração": [
        ("Cálculo determinístico, IA só explica", "FUNCIONA", "test_pi08"),
        ("Ferramenta fora do modo recusada", "FUNCIONA", "ai_report.py:597-598"),
        ("Degrada sem 500 na falha da IA", "FUNCIONA", "test_ia_fora_do_ar_429..."),
        ("Fila assíncrona", "NAO_ENCONTRADO", "rotas/chat.py:57"),
        ("Contexto enxuto para a IA", "FALHA", "ia_prompts.py:433-439 (corrigido em 09/12, não reavaliado)"),
        ("Versão do prompt no rastro", "NAO_ENCONTRADO", "01_analise_4_pilares.md §1.2"),
        ("Regressão automática de qualidade", "PARCIAL", "eval/fase2"),
    ],
    "Memória": [
        ("Conversa de curto prazo", "FUNCIONA", "ai_report.py:361-375"),
        ("Análise assinada (pesada)", "PARCIAL", "contexto_assinado.py"),
        ("Dados por empresa (cofre)", "FUNCIONA", "dados_empresa.py, cofre.py"),
        ("Isolamento no Supabase real", "PARCIAL", "G1 não verificado"),
        ("Detecção de parâmetro velho", "NAO_ENCONTRADO", "parametros_financeiros.py"),
    ],
    "Conhecimento": [
        ("Regra de reposição (10/11 casos)", "FUNCIONA", "conferencia_compras.py"),
        ("Base RAG revisada por especialista", "NAO_ENCONTRADO", "knowledge/*.md"),
        ("Taxas de canal preenchidas e datadas", "FALHA", "parametros_financeiros.json:2"),
        ("Fiscal validado por contador", "NAO_ENCONTRADO", "nucleo_financeiro.py:336-343"),
        ("Calendário comercial", "FUNCIONA", "data/calendario_comercial.json"),
    ],
}
NOTA_PILAR = {"Aprendizado": 3, "Orquestração": 6, "Memória": 5, "Conhecimento": 5}


def pilares() -> list[dict]:
    linhas = []
    for pilar, nota in NOTA_PILAR.items():
        linhas.append(
            {
                "pilar": pilar,
                "subcriterio": "",
                "status": "",
                "nota": nota,
                "meta_venda": META_VENDA,
                "origem": "LIDO",
                "fonte": f"01_analise_4_pilares.md ({DATA_AVALIACAO})",
            }
        )
        for nome, status, fonte in SUB[pilar]:
            linhas.append(
                {
                    "pilar": pilar,
                    "subcriterio": nome,
                    "status": status,
                    "nota": NOTA_STATUS[status],
                    "meta_venda": META_VENDA,
                    "origem": "HIPOTESE",
                    "fonte": f"status LIDO em {fonte}; nota pela regra FUNCIONA=10, PARCIAL=5, FALHA/NÃO ENCONTRADO=0",
                }
            )
    return linhas


# ------------------------------------------------------------------ 2. portões
PORTOES = [
    ("G1", "Isolamento em banco real", "NAO_VERIFICADO", True, "BLOQUEANTE", "Supabase real nunca testado"),
    ("G2", "Deploy comprovado com rollback", "FALHOU", True, "BLOQUEANTE", "nenhum deploy comprovado"),
    ("G3", "Cobrança por assinatura", "NAO_VERIFICADO", True, "BLOQUEANTE", "Stripe real nunca exercitado"),
    ("G4", "Custo de IA limitado", "FALHOU", True, "BLOQUEANTE", "teto furável; sem teto global"),
    ("G5", "Carga 25 simultâneos", "FALHOU", False, "ALTA", "p95 87 s contra 60 s"),
    ("G6", "Prompt injection e upload", "NAO_VERIFICADO", False, "ALTA", "modelo real não testado"),
    ("G7", "Monitoramento e alerta", "FALHOU", False, "ALTA", "sem alerta; Sentry desligado"),
    ("G8", "LGPD", "FALHOU", True, "BLOQUEANTE", "política sem controlador e DPO"),
    ("G9", "Cálculos e previsão", "FALHOU", True, "BLOQUEANTE", "previsão perde para média móvel"),
    ("G10", "Ativação < 30 min", "NAO_VERIFICADO", False, "MEDIA", "sem usuário real"),
    ("G11", "Valor real em 1-3 lojas", "FALHOU", True, "BLOQUEANTE", "nenhum dado de loja real"),
    ("G12", "Unit economics positivos", "FALHOU", False, "ALTA", "Essencial com margem negativa"),
    ("G13", "Oferta definida", "FALHOU", False, "MEDIA", "preço sem teste com cliente"),
    ("G14", "Defensabilidade", "FALHOU", False, "ALTA", "ERPs já têm sugestão de compra"),
    ("G15", "Canal comprovável", "NAO_VERIFICADO", False, "MEDIA", "nenhuma conversa de venda"),
]


def portoes() -> list[dict]:
    return [
        {
            "portao": g,
            "nome": nome,
            "status": status,
            "bloqueante": "sim" if bloq else "não",
            "gravidade": grav,
            "evidencia": ev,
            "origem": "LIDO",
            "fonte": f"02_portoes_aptidao.md ({DATA_AVALIACAO})",
        }
        for g, nome, status, bloq, grav, ev in PORTOES
    ]


# ------------------------------------------------------------------ 3. backtest
METODOS = {"alfred": "Alfred", "mm28": "Média móvel 28 d", "ano_ant": "Mesmo período ano anterior"}


def backtest() -> list[dict]:
    bruto = json.loads((AVAL / "logs" / "backtest_previsao.json").read_text(encoding="utf-8"))
    linhas = []
    for r in bruto:
        recorte = r["recorte"]
        classe = recorte.replace("ABC=", "") if recorte.startswith("ABC=") else recorte
        for chave, nome in METODOS.items():
            m = r.get(chave)
            if not m:
                continue
            linhas.append(
                {
                    "conjunto": r["conjunto"],
                    "recorte": classe,
                    "metodo": nome,
                    "wape_pct": m["wape"],
                    "mape_pct": m["mape"],
                    "vies_pct": m["vies"],
                    "n_previsoes": m["n"],
                    "origem": "MEDIDO",
                    "fonte": f"logs/backtest_previsao.json ({DATA_AVALIACAO}); dados de entrada SIMULADOS (fictícios)",
                }
            )
    return linhas


# ------------------------------------------------------------------ 4. carga
def carga() -> list[dict]:
    linhas = []
    medida = AQUI / "carga" / "carga_medida.jsonl"
    if medida.exists():
        for linha in medida.read_text().splitlines():
            d = json.loads(linha)
            linhas.append(_linha_carga(d, 1, "MEDIDO", f"visual/carga/carga_medida.jsonl ({HOJE}), código atual"))
    antiga = RAIZ / "auditoria_100usuarios" / "logs" / "carga_4proc.jsonl"
    for bruto in antiga.read_text().splitlines():
        if not bruto.strip():
            continue
        d = json.loads(bruto)
        if d["tamanho"] == "pequeno":
            linhas.append(_linha_carga(d, 4, "MEDIDO", "auditoria_100usuarios/logs/carga_4proc.jsonl (06/12/2026)"))
    return linhas


def _linha_carga(d: dict, processos: int, origem: str, fonte: str) -> dict:
    return {
        "usuarios": d["usuarios"],
        "processos": processos,
        "planilha": d["tamanho"],
        "p50_s": d["p50_s"],
        "p95_s": d["p95_s"],
        "p99_s": d["p99_s"],
        "erro_pct": d["erro_pct"],
        "acima_de_60s": d["acima_de_60s"],
        "cpu_pct_max": d["cpu_pct_max"],
        "memoria_mb_max": d["rss_mb_max"],
        "teto_hospedagem_s": 60,
        "origem": origem,
        "fonte": fonte + "; IA simulada com 6 s por chamada",
    }


# ------------------------------------------------------------------ 5. custo de IA
USD_BRL = 5.5  # HIPOTESE (03_premissas.csv)
CUSTO_MSG_USD = 0.069  # caracteres MEDIDOS (53,7 mil/chamada); tokens e preço por HIPOTESE de 3,5 car/token
MSGS_DIA = {"Essencial": 5, "Pro": 10}  # HIPOTESE (03_unit_economics.md)
TETO_PADRAO = 2.0  # LIDO cota_ia.py (sem teto por plano)
TETO_PLANO = {"Essencial": 0.40, "Pro": 1.50}  # LIDO: proposta ALFRED_TETO_IA_POR_PRICE (03_premissas.csv)


def custo_ia() -> list[dict]:
    L = []

    def add(item, plano, valor, unidade, origem, fonte):
        L.append({"item": item, "plano": plano, "valor": valor, "unidade": unidade, "origem": origem, "fonte": fonte})

    add("custo por chamada real (3 a 5 chamadas)", "", "", "US$", "NAO_VERIFICADO", "sem chave de teste nesta sessão")
    add("custo por análise (/api/report)", "", "", "US$", "NAO_VERIFICADO", "sem chave de teste nesta sessão")
    add(
        "custo por mensagem (estimado)",
        "",
        CUSTO_MSG_USD,
        "US$",
        "HIPOTESE",
        "53,7 mil caracteres MEDIDOS ÷ 3,5 car/token (HIPÓTESE) × US$ 2/US$ 10 por Mtok (LIDO) — 03_premissas.csv",
    )
    for plano, msgs in MSGS_DIA.items():
        add("uso médio por dia", plano, round(CUSTO_MSG_USD * msgs, 3), "US$/dia", "HIPOTESE", f"{msgs} mensagens/dia")
        add("teto por plano", plano, TETO_PLANO[plano], "US$/dia", "LIDO", "03_premissas.csv (proposta)")
    add("teto padrão sem plano", "", TETO_PADRAO, "US$/dia", "LIDO", "cota_ia.py:20-24")
    for contas in (100, 1000, 3000):
        add(
            f"exposição máxima com {contas} contas no teto padrão",
            "",
            round(contas * TETO_PADRAO * 30 * USD_BRL),
            "R$/mês",
            "HIPOTESE",
            "contas × US$ 2 × 30 dias × R$ 5,50 (03_unit_economics.md)",
        )
        add(
            f"exposição máxima com {contas} contas no teto Essencial",
            "Essencial",
            round(contas * TETO_PLANO["Essencial"] * 30 * USD_BRL),
            "R$/mês",
            "HIPOTESE",
            "contas × US$ 0,40 × 30 dias × R$ 5,50",
        )
        add(
            f"gasto médio com {contas} contas Essencial",
            "Essencial",
            round(contas * CUSTO_MSG_USD * MSGS_DIA["Essencial"] * 22 * USD_BRL),
            "R$/mês",
            "HIPOTESE",
            "contas × US$ 0,069 × 5 msgs × 22 dias × R$ 5,50",
        )
    return L


# ------------------------------------------------------------------ 6. unit economics
def unit_economics() -> list[dict]:
    with (AVAL / "03_unit_economics.csv").open(encoding="utf-8") as f:
        cenarios = list(csv.DictReader(f))
    L = []
    for c in cenarios:
        if c["sensibilidade"] != "IA x1.0 churn x1.0 CAC x1.0":
            continue
        cen = c["cenario"]
        base = {"plano": c["plano"], "cenario": cen}
        for item, campo, origem in (
            ("preço", "preco_brl", "HIPOTESE"),
            ("custo de IA", "ia_brl_mes", "HIPOTESE"),
            ("taxa de pagamento", "stripe_brl", "LIDO"),
            ("suporte", "suporte_brl", "HIPOTESE"),
            ("margem bruta", "margem_bruta_brl", "HIPOTESE"),
            ("margem bruta %", "margem_bruta_pct", "HIPOTESE"),
            ("CAC", "cac_brl", "HIPOTESE"),
            ("churn mensal", "churn_mensal", "HIPOTESE"),
            ("LTV", "ltv_brl", "HIPOTESE"),
            ("LTV/CAC", "ltv_cac", "HIPOTESE"),
            ("payback (meses)", "payback_meses", "HIPOTESE"),
        ):
            L.append({**base, "item": item, "valor": c[campo], "origem": origem, "fonte": "03_unit_economics.csv"})
        L.append({**base, "item": "infraestrutura", "valor": 3.0, "origem": "HIPOTESE", "fonte": "03_unit_economics.md"})
    L.append(
        {
            "plano": "Essencial",
            "cenario": "apos_correcao_prompt",
            "item": "ponto de equilíbrio (assinantes)",
            "valor": 12,
            "origem": "HIPOTESE",
            "fonte": "03_unit_economics.md (09/12/2026), sem pró-labore",
        }
    )
    # Sensibilidade (tornado): linhas com IA, churn ou CAC em dobro
    for c in cenarios:
        if c["cenario"] != "apos_correcao_prompt" or c["sensibilidade"] == "IA x1.0 churn x1.0 CAC x1.0":
            continue
        fator = {"IA x2": "custo de IA x2", "churn x2": "churn x2", "CAC x2": "CAC x2"}
        nome = next(v for k, v in fator.items() if k in c["sensibilidade"])
        for item, campo in (("margem bruta %", "margem_bruta_pct"), ("LTV/CAC", "ltv_cac")):
            L.append(
                {
                    "plano": c["plano"],
                    "cenario": f"sensibilidade: {nome}",
                    "item": item,
                    "valor": c[campo],
                    "origem": "HIPOTESE",
                    "fonte": "03_unit_economics.csv",
                }
            )
    return L


# ------------------------------------------------------------------ 7. escala
MIX_PRO = 0.30  # HIPOTESE: 30% Pro, 70% Essencial
ARPA = (1 - MIX_PRO) * 97 + MIX_PRO * 497
IA_CONTA = (1 - MIX_PRO) * 41.75 + MIX_PRO * 83.49  # 03_unit_economics.csv, após correção
SUPORTE_CONTA = (1 - MIX_PRO) * 15 + MIX_PRO * 60
STRIPE_CONTA = (1 - MIX_PRO) * 4.26 + MIX_PRO * 20.22
INFRA = {  # R$/mês. 100-3.000: ponto médio das faixas de 05_plano_escala; acima: R$ 10/conta (HIPOTESE)
    100: (600, "05_plano_escala: R$ 400-800"),
    1000: (5500, "05_plano_escala: R$ 3-8 mil"),
    3000: (30000, "05_plano_escala: R$ 20-40 mil"),
    10000: (100000, "extrapolado: R$ 10/conta"),
    15000: (150000, "extrapolado: R$ 10/conta"),
    50000: (500000, "extrapolado: R$ 10/conta"),
}
GARGALO = {
    100: ("Tempo de 60 s e 4,5 MB por requisição, sem fila", "MEDIDO", "25 simultâneos: p95 87 s (carga.csv)"),
    1000: ("Conexões do banco e jobs simultâneos", "HIPOTESE", "05_plano_escala, degrau 2"),
    3000: ("Tempo de função para lojas grandes; custo de banco", "HIPOTESE", "05_plano_escala, degrau 3"),
    10000: ("Limite de tokens por minuto da API de IA", "HIPOTESE", "não estudado nos relatórios"),
    15000: ("Cotas de Redis e do banco (comandos, linhas)", "HIPOTESE", "não estudado nos relatórios"),
    50000: ("Suporte humano e dependência de um provedor de IA", "HIPOTESE", "não estudado nos relatórios"),
}


def escala() -> list[dict]:
    L = []
    for n, (infra, fonte_infra) in INFRA.items():
        mrr = n * ARPA
        ia, sup, stripe = n * IA_CONTA, n * SUPORTE_CONTA, n * STRIPE_CONTA
        margem = mrr - ia - sup - stripe - infra
        g, origem_g, fonte_g = GARGALO[n]
        L.append(
            {
                "assinantes": n,
                "mrr_brl": round(mrr),
                "custo_ia_brl": round(ia),
                "infra_brl": infra,
                "suporte_brl": round(sup),
                "taxa_pagamento_brl": round(stripe),
                "margem_bruta_brl": round(margem),
                "margem_bruta_pct": round(100 * margem / mrr, 1),
                "primeiro_gargalo": g,
                "origem_gargalo": origem_g,
                "fonte_gargalo": fonte_g,
                "origem": "HIPOTESE",
                "fonte": f"mix {int(MIX_PRO * 100)}% Pro; custos por conta de 03_unit_economics.csv; infra {fonte_infra}",
            }
        )
    return L


def projecao() -> list[dict]:
    """MRR e assinantes por mês em 3 cenários (tudo HIPOTESE). Crescimento
    líquido mensal constante a partir de 10 pilotos, limitado a 50 mil."""
    cenarios = {"conservador": 0.08, "base": 0.15, "otimista": 0.25}
    L = []
    for nome, g in cenarios.items():
        n = 10.0
        for mes in range(0, 61):
            L.append(
                {
                    "cenario": nome,
                    "mes": mes,
                    "assinantes": round(n),
                    "mrr_brl": round(n * ARPA),
                    "faixa_baixa": round(n * 0.7),
                    "faixa_alta": round(min(n * 1.3, 65000)),
                    "crescimento_liquido_mensal": g,
                    "origem": "HIPOTESE",
                    "fonte": f"10 pilotos no mês 0; +{int(g * 100)}%/mês líquido; faixa ±30%; ARPA R$ {ARPA:.0f}",
                }
            )
            n = min(n * (1 + g), 50000)
    return L


# ------------------------------------------------------------------ 8. riscos
RISCOS = [
    ("Vazamento entre clientes", 2, 5, "G1 + teste de isolamento em todo deploy"),
    ("Custo de IA fora do teto", 3, 4, "teto por plano reservado antes da chamada; teto global"),
    ("Previsão pior que o ERP do cliente", 4, 5, "corrigir G9; backtest da loja no onboarding"),
    ("Dependência de um canal de aquisição", 4, 3, "testar 2 canais no degrau 1"),
    ("LGPD incompleta no 1º pagante", 3, 4, "G8: controlador, DPO, operadores, DPAs"),
    ("ERP lançar recurso equivalente", 4, 4, "prova por backtest e fluxo completo dentro do Alfred"),
    ("Instabilidade sob carga (60 s)", 4, 4, "fila assíncrona e resposta enxuta (G5)"),
    ("Mudança de API de marketplace/ERP", 3, 3, "adaptadores isolados e testes de contrato"),
    ("Dependência de um provedor de IA", 2, 3, "o Alfred entrega as contas sem IA; plano de saída"),
]


def riscos() -> list[dict]:
    return [
        {
            "risco": r,
            "probabilidade": p,
            "impacto": i,
            "mitigacao": m,
            "origem": "HIPOTESE",
            "fonte": "05_plano_escala (baixa=2, média=3, alta=4; crítico=5) e 00_VEREDITO",
        }
        for r, p, i, m in RISCOS
    ]


# ------------------------------------------------------------------ 9. roadmap
ROADMAP = [  # (id, item, portão, dias, depende de, responsável, fase)
    (1, "Previsão sem defeito (tendência, sazonalidade, evento)", "G9", 3.5, "", "fundador + Claude Code", "piloto"),
    (2, "Método por SKU pelo menor erro recente", "G9", 2, "1", "fundador + Claude Code", "piloto"),
    (3, "Investigar divergência de pouco histórico", "G9", 0.5, "", "fundador + Claude Code", "piloto"),
    (4, "Prompt só com resumo", "G4,G5", 1.5, "", "fundador + Claude Code", "piloto"),
    (5, "Teto de IA por plano, global e no /api/report", "G4", 1, "4", "fundador + Claude Code", "piloto"),
    (6, "Deploy de preview + rollback documentado", "G2", 1, "", "fundador", "piloto"),
    (7, "Isolamento no Supabase de branch", "G1", 0.25, "6", "fundador", "piloto"),
    (8, "Stripe em modo teste (roteiro completo)", "G3", 1, "6", "fundador", "piloto"),
    (9, "Dados legais, DPO, operadores e DPAs", "G8", 1, "", "fundador + jurídico", "piloto"),
    (10, "Resposta enxuta, upload por storage, sem bloquear o loop", "G5", 3.5, "6", "fundador + Claude Code", "venda"),
    (11, "Sentry, monitor externo e alerta de custo", "G7", 0.75, "6", "fundador", "venda"),
    (12, "3 chamadas reais + rodada 5 da prova", "G6", 0.5, "4", "fundador + avaliador", "venda"),
    (13, "Backtest em 1 a 3 lojas reais autorizadas", "G11", 3, "1,2", "fundador + lojistas", "venda"),
    (14, "Teto e preço refeitos com custo real", "G12,G13", 0.5, "12", "fundador", "venda"),
]
FEITO = {  # LIDO dos commits de 09/12/2026 (etapas 2 a 4); não reavaliado pelo avaliador independente
    4: "feito em 09/12",
    5: "feito em 09/12; falha aberta: reforço de evento fura o teto (payload_analise.py:519-520)",
    11: "parcial em 09/12: health com banco e Redis; sem alerta",
}
INICIO = date(2026, 12, 10)  # HIPOTESE: início no próximo dia útil


def _somar_dias_uteis(d: date, dias: float) -> date:
    restante = max(1, round(dias + 0.49))  # meio dia ocupa o dia
    while restante > 0:
        d += timedelta(days=1)
        if d.weekday() < 5:
            restante -= 1
    return d


def roadmap() -> list[dict]:
    fim: dict[int, date] = {}
    L = []
    cursor = INICIO - timedelta(days=1)
    for i, item, portao, dias, dep, resp, fase in ROADMAP:
        # 1 pessoa: em série, depois das dependências
        inicio_base = max([cursor] + [fim[int(x)] for x in dep.split(",") if x])
        termino = _somar_dias_uteis(inicio_base, dias)
        inicio = inicio_base + timedelta(days=1)
        while inicio.weekday() >= 5:
            inicio += timedelta(days=1)
        fim[i] = termino
        cursor = termino
        L.append(
            {
                "id": i,
                "item": item,
                "portao": portao,
                "esforco_dias": dias,
                "dependencia": dep,
                "inicio": inicio.isoformat(),
                "fim": termino.isoformat(),
                "responsavel": resp,
                "fase": fase,
                "status": FEITO.get(i, "a fazer"),
                "gatilho": "piloto controlado (até 10 contas)" if i == 9 else ("apto a vender" if i == 14 else ""),
                "origem": "HIPOTESE",
                "fonte": "04_plano_ficar_apto.md (esforço: ponto médio da faixa; datas em série, 1 pessoa)",
            }
        )
    ultimo = fim[14]
    for nome, meses, gatilho in (
        ("Degrau 1: 0 a 100 assinantes", 6, "churn < 5% por 2 meses, margem ≥ 60%"),
        ("Degrau 2: 100 a 1.000", 12, "churn < 3,5%, NRR > 100%, margem ≥ 70%"),
        ("Degrau 3: 1.000 a 3.000", 12, "LTV/CAC > 3 e payback < 12 meses"),
    ):
        inicio = ultimo + timedelta(days=1)
        ultimo = inicio + timedelta(days=30 * meses)
        L.append(
            {
                "id": len(L) + 1,
                "item": nome,
                "portao": "",
                "esforco_dias": "",
                "dependencia": str(len(L)),
                "inicio": inicio.isoformat(),
                "fim": ultimo.isoformat(),
                "responsavel": "fundador + time do degrau",
                "fase": "escala",
                "status": "condicional ao item 14",
                "gatilho": gatilho,
                "origem": "HIPOTESE",
                "fonte": f"05_plano_escala_100_1000_3000.md (duração de {meses} meses: HIPÓTESE)",
            }
        )
    return L


# ------------------------------------------------------------------ 12. funil
FUNIL = [
    ("Criar conta (e-mail e senha)", "confirmação de e-mail", "public/auth.js:187"),
    ("Cartão no checkout do Stripe", "cartão antes de ver valor", "assinatura.py:141-143"),
    ("Baixar modelos de planilha", "", "/modelos/{vendas,estoque,fornecedores}.csv"),
    ("Exportar vendas e estoque do ERP", "formato e período", "02_portoes_aptidao.md G10"),
    ("Montar planilha de fornecedores à mão", "horas com 100 SKUs (mais provável)", "ingest.py:275-293"),
    ("Enviar e ler a 1ª recomendação", "", "rotas/chat.py:57"),
]


def funil() -> list[dict]:
    return [
        {
            "etapa": i + 1,
            "nome": nome,
            "pessoas_pct": "",  # NAO_VERIFICADO: sem usuário real
            "abandono_provavel": abandono,
            "origem": "NAO_VERIFICADO",
            "origem_abandono": "HIPOTESE" if abandono else "",
            "fonte": f"fluxo LIDO em {fonte}; conversão sem medição",
        }
        for i, (nome, abandono, fonte) in enumerate(FUNIL)
    ]


if __name__ == "__main__":
    gravar("pilares.csv", pilares())
    gravar("portoes.csv", portoes())
    gravar("backtest.csv", backtest())
    gravar("carga.csv", carga())
    gravar("custo_ia.csv", custo_ia())
    gravar("unit_economics.csv", unit_economics())
    gravar("escala.csv", escala())
    gravar("projecao.csv", projecao())
    gravar("riscos.csv", riscos())
    gravar("roadmap.csv", roadmap())
    gravar("funil.csv", funil())
