"""Gera uma loja de e-commerce multicanal SIMULADA (semente fixa) para testar o Alfred.

Saídas em simulacao/dados/:
- entrada/  (o que o lojista enviaria ao Alfred, de propósito "sujo"):
    vendas.csv        separador ';', colunas com nomes variados, datas em 3 formatos,
                      números com vírgula, preço "R$ 1.234,56", linhas em branco,
                      pedidos cancelados/devolvidos, coluna de promoção
    estoque.csv       nomes variados, SKU duplicado (mesmo depósito repetido), em trânsito
    fornecedores.csv  4 fornecedores, prazo médio e máximo, pedido mínimo, caixa, custo
- gabarito/ (NUNCA enviado ao Alfred):
    demanda_real.csv          demanda verdadeira diária por SKU (inclui venda perdida e
                              os 60 dias FUTUROS após a data da análise)
    lead_time_real.csv        prazo que cada fornecedor vai de fato cumprir no próximo pedido
    skus.csv                  perfil de cada SKU (tipo, categoria, casos difíceis)

Data da análise: 01/12/2026. Histórico: 01/12/2025 a 30/11/2026 (365 dias).
Futuro (gabarito): 01/12/2026 a 29/01/2027 (60 dias, com o Natal).
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

import numpy as np

SEMENTE = 2026
HOJE = date(2026, 12, 1)
INICIO = HOJE - timedelta(days=365)
FUTURO = 60
DIAS = [INICIO + timedelta(days=i) for i in range(365 + FUTURO)]
SAIDA = Path(__file__).resolve().parent / "dados"
CANAIS = {"Mercado Livre": 0.55, "Shopee": 0.30, "Site próprio": 0.15}
CATEGORIAS = {
    # categoria: fator por mês (jan..dez), quem sente Dia das Mães
    "Eletrônicos": ([0.85, 0.8, 0.9, 0.9, 1.0, 0.95, 0.95, 1.0, 1.0, 1.05, 1.3, 1.5], False),
    "Casa": ([0.9, 0.9, 1.0, 1.0, 1.05, 1.0, 1.0, 1.0, 0.95, 1.0, 1.15, 1.3], False),
    "Moda": ([0.8, 0.85, 1.0, 1.05, 1.2, 0.95, 0.9, 0.95, 1.0, 1.05, 1.2, 1.4], True),
    "Beleza": ([0.9, 0.9, 1.0, 1.0, 1.4, 1.0, 0.95, 1.0, 1.0, 1.0, 1.15, 1.35], True),
}
SEMANA = [1.05, 1.1, 1.08, 1.05, 1.0, 0.85, 0.87]  # seg..dom
FORNECEDORES = {
    # nome: (prazo médio, prazo máximo declarado, prazo variável?)
    "Alfa Distribuidora": (12, 12, False),
    "Beta Importados": (25, 45, True),
    "Gama Atacado": (7, 7, False),
    "Delta Trading": (30, 50, True),
}


def black_friday(ano: int) -> date:
    d = date(ano, 11, 30)
    while d.weekday() != 4:
        d -= timedelta(days=1)
    return d


def dia_das_maes(ano: int) -> date:
    d = date(ano, 5, 1)
    while d.weekday() != 6:
        d += timedelta(days=1)
    return d + timedelta(days=7)


def fator_evento(d: date, sente_maes: bool) -> float:
    f = 1.0
    bf = black_friday(d.year)
    if bf - timedelta(days=3) <= d <= bf + timedelta(days=1):
        f *= 3.0
    natal = date(d.year, 12, 25)
    if natal - timedelta(days=12) <= d <= natal - timedelta(days=1):
        f *= 1.8
    if sente_maes:
        m = dia_das_maes(d.year)
        if m - timedelta(days=7) <= d <= m - timedelta(days=1):
            f *= 1.7
    return f


def main() -> None:
    rng = np.random.default_rng(SEMENTE)
    random.seed(SEMENTE)
    (SAIDA / "entrada").mkdir(parents=True, exist_ok=True)
    (SAIDA / "gabarito").mkdir(parents=True, exist_ok=True)

    skus = []
    n = 150
    idx = list(range(n))
    rng.shuffle(idx)
    intermitentes = set(idx[:22])  # 15%
    novos = set(idx[22:32])  # 10 SKUs novos
    com_ruptura = set(idx[32:52])  # 20 SKUs com ruptura no histórico
    promocao = idx[52:55]  # 3 promoções
    devolucao_alta = set(idx[55:63])  # 8 SKUs com devolução de 15–25%
    ruptura_atual = set(idx[63:68])  # 5 SKUs zerados hoje (sem estoque)
    nomes_forn = list(FORNECEDORES)

    for i in range(n):
        cat = list(CATEGORIAS)[i % 4]
        preco = round(float(rng.uniform(25, 350)), 2)
        custo = round(preco * float(rng.uniform(0.35, 0.6)), 2)
        tipo = "intermitente" if i in intermitentes else "novo" if i in novos else "regular"
        skus.append({
            "sku": f"LJ{i + 1:04d}", "categoria": cat, "preco": preco, "custo": custo, "tipo": tipo,
            "base": float(rng.lognormal(mean=1.3, sigma=0.8)) if tipo == "regular" else float(rng.uniform(2, 12)),
            "tendencia_ano": float(rng.uniform(-0.3, 0.5)),
            "ruptura_hist": i in com_ruptura, "promocao": i in promocao,
            "devolucao": float(rng.uniform(0.15, 0.25)) if i in devolucao_alta else float(rng.uniform(0.0, 0.04)),
            "ruptura_atual": i in ruptura_atual,
            "lancamento": HOJE - timedelta(days=int(rng.integers(10, 29))) if tipo == "novo" else INICIO,
            "fornecedores": sorted(random.sample(nomes_forn, k=1 if rng.random() < 0.6 else 2)),
            "moq": int(rng.choice([1, 6, 12, 24, 50, 100])), "caixa": int(rng.choice([1, 1, 6, 12])),
        })

    demanda_real = []  # (data, sku, demanda, vendida, perdida)
    vendas_linhas = []
    pedido = 100000
    janelas_promo = {}
    for s in skus:
        if s["promocao"]:
            ini = INICIO + timedelta(days=int(rng.integers(120, 300)))
            janelas_promo[s["sku"]] = (ini, ini + timedelta(days=6))
        rupturas = []
        if s["ruptura_hist"]:
            for _ in range(int(rng.integers(1, 3))):
                ini = INICIO + timedelta(days=int(rng.integers(30, 330)))
                rupturas.append((ini, ini + timedelta(days=int(rng.integers(7, 21)))))
        if s["ruptura_atual"]:
            rupturas.append((HOJE - timedelta(days=int(rng.integers(5, 15))), HOJE - timedelta(days=1)))
        meses, sente_maes = CATEGORIAS[s["categoria"]]
        for k, d in enumerate(DIAS):
            if d < s["lancamento"]:
                continue
            if s["tipo"] == "intermitente":
                lam = 0.0
                dem = int(rng.integers(3, 16)) if rng.random() < 0.08 else 0
            else:
                tendencia = 1 + s["tendencia_ano"] * (k / 365)
                lam = s["base"] * tendencia * SEMANA[d.weekday()] * meses[d.month - 1] * fator_evento(d, sente_maes)
                promo = janelas_promo.get(s["sku"])
                if promo and promo[0] <= d <= promo[1]:
                    lam *= 3.0
                elif promo and promo[1] < d <= promo[1] + timedelta(days=14):
                    lam *= 0.6  # demanda antecipada pela promoção
                dem = int(rng.negative_binomial(5, 5 / (5 + lam))) if lam > 0 else 0
            sem_estoque = any(a <= d <= b for a, b in rupturas)
            vendida = 0 if (sem_estoque and d < HOJE) else dem
            demanda_real.append((d.isoformat(), s["sku"], dem, vendida if d < HOJE else "", (dem - vendida) if d < HOJE else ""))
            if d >= HOJE or vendida == 0:
                continue
            restante = vendida
            for canal, peso in CANAIS.items():
                q = int(round(vendida * peso)) if canal != "Site próprio" else restante
                q = min(q, restante)
                restante -= q
                if q <= 0:
                    continue
                pedido += 1
                status = "Devolvido" if rng.random() < s["devolucao"] else ("Cancelado" if rng.random() < 0.02 else "Entregue")
                em_promo = "Sim" if (janelas_promo.get(s["sku"]) and janelas_promo[s["sku"]][0] <= d <= janelas_promo[s["sku"]][1]) else "Não"
                vendas_linhas.append((d, s["sku"], canal, q, s["preco"] * (0.8 if em_promo == "Sim" else 1), status, pedido, em_promo))

    # ---------------- vendas.csv (sujo) ----------------
    def data_suja(d: date) -> str:
        r = rng.random()
        return d.strftime("%d/%m/%Y") if r < 0.6 else d.isoformat() if r < 0.85 else d.strftime("%d/%m/%Y 14:%M")

    def dinheiro(v: float) -> str:
        texto = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        return f"R$ {texto}" if rng.random() < 0.5 else texto

    with (SAIDA / "entrada" / "vendas.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Data da Venda", "Cód. Produto", "Canal de Venda", "Qtde", "Valor Unitário", "Situação Pedido", "Número Pedido", "Promoção"])
        for linha in vendas_linhas:
            d, sku, canal, q, preco, status, ped, promo = linha
            w.writerow([data_suja(d), sku, canal, q, dinheiro(preco), status, ped, promo])
            if rng.random() < 0.003:
                f.write("\n")  # linha em branco
            if rng.random() < 0.002:
                w.writerow([data_suja(d), sku, canal, q, dinheiro(preco), status, ped, promo])  # pedido exportado 2x

    # ---------------- estoque.csv (sujo) ----------------
    vendida_30 = {}
    for d, sku, _dem, vend, _ in demanda_real:
        if vend != "" and date.fromisoformat(d) >= HOJE - timedelta(days=30):
            vendida_30[sku] = vendida_30.get(sku, 0) + vend
    with (SAIDA / "entrada" / "estoque.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Código SKU", "Descrição", "Saldo Estoque", "Armazém", "A Caminho"])
        for s in skus:
            if s["ruptura_atual"]:
                saldo = 0
            else:
                saldo = int(vendida_30.get(s["sku"], 5) * float(rng.uniform(0.3, 2.5)))
            transito = int(rng.integers(20, 80)) if rng.random() < 0.15 else 0
            w.writerow([s["sku"], f"Produto {s['categoria']} {s['sku'][-4:]}", saldo, "Galpão SP", transito])
            if rng.random() < 0.03:
                w.writerow([s["sku"], f"Produto {s['categoria']} {s['sku'][-4:]}", saldo, "Galpão SP", transito])  # duplicado
            s["estoque"], s["transito"] = saldo, transito

    # ---------------- fornecedores.csv ----------------
    with (SAIDA / "entrada" / "fornecedores.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Código SKU", "Nome Fornecedor", "Prazo Entrega (dias)", "Prazo Máximo Entrega", "Pedido Mínimo", "Unidades por Caixa", "Preço de Custo"])
        for s in skus:
            for j, nome in enumerate(s["fornecedores"]):
                medio, maximo, _ = FORNECEDORES[nome]
                custo = s["custo"] * (1 if j == 0 else float(rng.uniform(0.92, 1.12)))
                w.writerow([s["sku"], nome, medio, maximo, s["moq"], s["caixa"], f"{custo:.2f}".replace(".", ",")])

    # ---------------- gabarito ----------------
    with (SAIDA / "gabarito" / "demanda_real.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["data", "sku", "demanda_real", "vendida_observada", "venda_perdida"])
        w.writerows(demanda_real)
    with (SAIDA / "gabarito" / "lead_time_real.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["fornecedor", "lead_time_real_proximo_pedido"])
        for nome, (medio, maximo, variavel) in FORNECEDORES.items():
            w.writerow([nome, int(rng.integers(medio, maximo + 1)) if variavel else medio])
    with (SAIDA / "gabarito" / "skus.csv").open("w", encoding="utf-8", newline="") as f:
        campos = ["sku", "categoria", "tipo", "preco", "custo", "ruptura_hist", "ruptura_atual", "promocao", "devolucao",
                  "lancamento", "fornecedores", "moq", "caixa", "estoque", "transito"]
        w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        w.writeheader()
        for s in skus:
            w.writerow({**s, "fornecedores": "|".join(s["fornecedores"]), "lancamento": s["lancamento"].isoformat()})
    print(f"SIMULADO: {n} SKUs, {len(vendas_linhas)} linhas de venda, semente {SEMENTE}, análise em {HOJE}")


if __name__ == "__main__":
    main()
