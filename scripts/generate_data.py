"""
Gera dados FICTÍCIOS realistas para o MVP do agente de compras.

Cria /data/vendas.csv, /data/estoque.csv e /data/fornecedores.csv com:
  - ~18 SKUs plausíveis para um e-commerce brasileiro genérico
  - 60 dias de histórico de vendas em dois canais (Mercado Livre e Shopee)
  - Pelo menos 2 SKUs em risco de ruptura (estoque baixo + alta velocidade)
  - Pelo menos 2 SKUs com excesso de estoque parado (baixa velocidade + estoque alto)
  - 1 SKU com dois fornecedores diferentes (para comparar margem)

Reprodutível via seed fixo. Rode com: python scripts/generate_data.py
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_DAYS = 60
DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Catálogo de produtos com perfil de venda (média de unidades/dia por canal).
# "perfil" só é usado para gerar os dados; não existe na planilha final.
CATALOGO = [
    # sku,      produto,                                   ml_mean, shopee_mean, preco_unitario, perfil
    ("SKU001", "Fone de Ouvido Bluetooth TWS",               6.0,   5.0,   89.90,  "rapido"),   # -> risco de ruptura
    ("SKU002", "Power Bank 10000mAh",                        2.5,   2.0,  109.90,  "normal"),
    ("SKU003", "Capa de Silicone Universal para Celular",    3.0,   3.5,   24.90,  "normal"),
    ("SKU004", "Cabo USB-C 1m",                               4.0,   3.0,   19.90,  "normal"),   # -> 2 fornecedores
    ("SKU005", "Smartwatch Fitness X1",                       1.2,   1.0,  219.90,  "normal"),
    ("SKU006", "Mouse sem Fio 2.4GHz",                        2.0,   1.5,   49.90,  "normal"),
    ("SKU007", "Teclado Mecânico ABNT2",                      0.8,   0.6,  199.90,  "lento"),
    ("SKU008", "Caixa de Som Bluetooth Portátil",             5.5,   4.5,  129.90,  "rapido"),   # -> risco de ruptura
    ("SKU009", "Suporte Veicular para Celular",               1.5,   1.2,   34.90,  "normal"),
    ("SKU010", "Película de Vidro 3D",                        3.5,   4.0,   14.90,  "normal"),
    ("SKU011", "Carregador Veicular Turbo USB-C",             1.8,   1.4,   39.90,  "normal"),
    ("SKU012", "Adaptador USB-C para P2",                     1.0,   0.9,   24.90,  "normal"),
    ("SKU013", "Luminária de Mesa LED USB",                   0.5,   0.4,   59.90,  "lento"),    # -> excesso de estoque
    ("SKU014", "Organizador de Cabos (kit)",                  0.3,   0.3,   22.90,  "lento"),    # -> excesso de estoque
    ("SKU015", "Mini Ventilador USB",                         1.1,   1.0,   32.90,  "normal"),
    ("SKU016", "Suporte para Notebook",                       0.9,   0.7,   79.90,  "normal"),
    ("SKU017", "Kit Limpeza para Eletrônicos",                0.2,   0.2,   18.90,  "lento"),    # -> excesso de estoque
    ("SKU018", "Anel de Luz LED para Selfie",                 0.7,   0.6,   69.90,  "normal"),
]

FORNECEDORES = {
    "SKU001": [("Fornecedor Alfa Eletrônicos", 20, 100, 55.00, True)],
    "SKU002": [("Fornecedor Beta Imports", 15, 50, 62.00, True)],
    "SKU003": [("Fornecedor Gama Acessórios", 7, 200, 8.50, True)],
    "SKU004": [
        ("Fornecedor Gama Acessórios", 7, 300, 6.90, True),
        ("Fornecedor Delta Cabos & Cia", 25, 500, 5.20, True),
    ],
    "SKU005": [("Fornecedor Épsilon Wearables", 30, 30, 130.00, True)],
    "SKU006": [("Fornecedor Beta Imports", 15, 80, 27.00, True)],
    "SKU007": [("Fornecedor Zeta Periféricos", 20, 40, 120.00, True)],
    "SKU008": [("Fornecedor Alfa Eletrônicos", 20, 60, 78.00, True)],
    "SKU009": [("Fornecedor Gama Acessórios", 7, 150, 15.90, True)],
    "SKU010": [("Fornecedor Gama Acessórios", 7, 300, 5.50, True)],
    "SKU011": [("Fornecedor Delta Cabos & Cia", 25, 150, 18.00, True)],
    "SKU012": [("Fornecedor Delta Cabos & Cia", 25, 200, 9.90, True)],
    "SKU013": [("Fornecedor Épsilon Wearables", 30, 40, 28.00, True)],
    "SKU014": [("Fornecedor Beta Imports", 15, 100, 9.50, True)],
    "SKU015": [("Fornecedor Zeta Periféricos", 20, 60, 14.00, True)],
    "SKU016": [("Fornecedor Beta Imports", 15, 40, 35.00, True)],
    "SKU017": [("Fornecedor Gama Acessórios", 7, 100, 7.00, True)],
    "SKU018": [("Fornecedor Épsilon Wearables", 30, 50, 25.00, True)],
}


def gerar_vendas(rng: np.random.Generator) -> pd.DataFrame:
    hoje = dt.date(2026, 9, 17)
    datas = [hoje - dt.timedelta(days=i) for i in range(N_DAYS, 0, -1)]

    linhas = []
    for sku, _produto, ml_mean, shopee_mean, preco, _perfil in CATALOGO:
        for canal, media in (("Mercado Livre", ml_mean), ("Shopee", shopee_mean)):
            vendas_dia = rng.poisson(lam=media, size=len(datas))
            for data, qtd in zip(datas, vendas_dia):
                if qtd <= 0:
                    continue
                variacao_preco = rng.normal(loc=1.0, scale=0.03)
                preco_unitario = round(max(preco * variacao_preco, 0.5), 2)
                linhas.append(
                    {
                        "data": data.isoformat(),
                        "sku": sku,
                        "canal": canal,
                        "quantidade": int(qtd),
                        "preco_unitario": preco_unitario,
                    }
                )

    df = pd.DataFrame(linhas).sort_values(["data", "sku", "canal"]).reset_index(drop=True)
    return df


def velocidade_30d(vendas: pd.DataFrame, sku: str) -> float:
    hoje = dt.date(2026, 9, 17)
    corte = hoje - dt.timedelta(days=30)
    sub = vendas[(vendas["sku"] == sku) & (pd.to_datetime(vendas["data"]).dt.date > corte)]
    return sub["quantidade"].sum() / 30.0


def gerar_estoque(vendas: pd.DataFrame) -> pd.DataFrame:
    linhas = []
    for sku, produto, _ml, _shopee, _preco, perfil in CATALOGO:
        vel = velocidade_30d(vendas, sku)
        vel = max(vel, 0.05)  # evita zero absoluto
        lead_time = FORNECEDORES[sku][0][1]

        if perfil == "rapido":
            # Estoque cobre bem menos que o lead time do fornecedor -> risco de ruptura.
            estoque_atual = int(round(vel * lead_time * 0.35))
            estoque_minimo = int(round(vel * 10))
        elif perfil == "lento":
            # Estoque parado, cobertura bem acima de 60 dias -> excesso.
            estoque_atual = int(round(vel * 220)) + 40
            estoque_minimo = int(round(vel * 15)) + 5
        else:
            dias_cobertura_alvo = 20
            estoque_atual = int(round(vel * dias_cobertura_alvo))
            estoque_minimo = int(round(vel * 7))

        linhas.append(
            {
                "sku": sku,
                "produto": produto,
                "estoque_atual": max(estoque_atual, 0),
                "estoque_minimo": max(estoque_minimo, 1),
                "deposito": "Estoque Central (compartilhado ML + Shopee)",
            }
        )
    return pd.DataFrame(linhas)


def gerar_fornecedores() -> pd.DataFrame:
    linhas = []
    for sku, lista in FORNECEDORES.items():
        for fornecedor, lead_time, moq, custo, ativo in lista:
            linhas.append(
                {
                    "sku": sku,
                    "fornecedor": fornecedor,
                    "lead_time_dias": lead_time,
                    "quantidade_minima_pedido": moq,
                    "custo_unitario": custo,
                    "ativo": ativo,
                }
            )
    return pd.DataFrame(linhas)


def main() -> None:
    rng = np.random.default_rng(SEED)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    vendas = gerar_vendas(rng)
    estoque = gerar_estoque(vendas)
    fornecedores = gerar_fornecedores()

    vendas.to_csv(DATA_DIR / "vendas.csv", index=False)
    estoque.to_csv(DATA_DIR / "estoque.csv", index=False)
    fornecedores.to_csv(DATA_DIR / "fornecedores.csv", index=False)

    print(f"Gerado: {DATA_DIR / 'vendas.csv'} ({len(vendas)} linhas)")
    print(f"Gerado: {DATA_DIR / 'estoque.csv'} ({len(estoque)} linhas)")
    print(f"Gerado: {DATA_DIR / 'fornecedores.csv'} ({len(fornecedores)} linhas)")


if __name__ == "__main__":
    main()
