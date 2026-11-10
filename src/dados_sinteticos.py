"""
Histórico SINTÉTICO com padrões CONHECIDOS (sazonalidade semanal e anual
por categoria, tendência por SKU, Black Friday, promoções com lift
conhecido, rupturas censuradas, SKUs intermitentes e lançamentos), para:

- testar que `forecast.py` recupera os padrões que foram colocados nos dados
  (tests/test_forecast_sintetico.py);
- rodar o backtest baseline × previsão (scripts/backtest_sintetico.py).

Nada aqui é dado real. Reprodutível por `seed`.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from forecast import REGRAS_DATA_CALCULAVEL

# Black Friday com a mesma regra de data do calendário comercial de
# produção (forecast.REGRAS_DATA_CALCULAVEL), janela de 3 dias antes e depois.
BLACK_FRIDAY_DIAS_ANTES = 3
BLACK_FRIDAY_DIAS_DEPOIS = 3

# Padrões verdadeiros por categoria. semanal: segunda..domingo; mensal:
# multiplicador por mês (1 = sem efeito); lift: efeito de promoção.
CATEGORIAS = {
    "Eletrônicos": {
        "semanal": [0.90, 0.90, 0.95, 1.00, 1.10, 1.25, 0.90],
        "mensal": {11: 1.6, 12: 1.4, 1: 0.8},
        "black_friday": 2.5,
        "lift": 1.8,
    },
    "Casa": {
        "semanal": [1.05, 1.05, 1.00, 1.00, 0.95, 1.00, 0.95],
        "mensal": {5: 1.3, 12: 1.2, 2: 0.85},
        "black_friday": 1.5,
        "lift": 1.4,
    },
    "Moda": {
        "semanal": [0.85, 0.85, 0.90, 0.95, 1.10, 1.30, 1.05],
        "mensal": {6: 1.2, 12: 1.3, 3: 0.85},
        "black_friday": 2.0,
        "lift": 2.2,
    },
    "Brinquedos": {
        "semanal": [0.85, 0.85, 0.90, 0.95, 1.05, 1.35, 1.05],
        "mensal": {10: 1.8, 12: 1.7, 1: 0.7},
        "black_friday": 1.8,
        "lift": 1.6,
    },
}


@dataclass
class DadosSinteticos:
    vendas: pd.DataFrame
    estoque: pd.DataFrame
    fornecedores: pd.DataFrame
    hoje: pd.Timestamp
    # Demanda diária REAL (sku, data, quantidade) — inclusive nos dias de
    # ruptura, em que `vendas` registra 0. É contra ela que o backtest mede.
    demanda: pd.DataFrame
    verdade: dict = field(default_factory=dict)


def _semanal_normalizado(fatores) -> np.ndarray:
    f = np.asarray(fatores, dtype=float)
    return f / f.mean()


def gerar_historico_sintetico(
    n_skus_por_categoria: int = 10,
    dias: int = 800,
    hoje: pd.Timestamp = pd.Timestamp("2026-10-01"),
    seed: int = 42,
    fracao_intermitentes: float = 0.15,
    fracao_lancamentos: float = 0.10,
    rupturas_no_historico: bool = True,
    dias_finais_sem_ruptura: int = 120,
) -> DadosSinteticos:
    """Gera `n_skus_por_categoria` SKUs em cada categoria de `CATEGORIAS`.

    Demanda esperada do SKU no dia t = nível × (1+crescimento)^(anos) ×
    semanal[dia] × mensal[mês] × (BF na janela) × (lift se em promoção);
    vendas = Poisson dessa demanda. Rupturas (vendas 0, em_ruptura=True)
    só acontecem fora dos últimos `dias_finais_sem_ruptura` dias, para o
    período de avaliação do backtest ter demanda totalmente observada."""
    rng = np.random.default_rng(seed)
    hoje = pd.Timestamp(hoje).normalize()
    datas = pd.date_range(end=hoje - pd.Timedelta(days=1), periods=dias, freq="D")
    anos = (np.arange(dias) - (dias - 1)) / 365.0
    em_bf = np.zeros(dias, dtype=bool)
    for ano in range(datas[0].year, datas[-1].year + 1):
        dia_bf = REGRAS_DATA_CALCULAVEL["black_friday"](ano)
        ini = dia_bf - pd.Timedelta(days=BLACK_FRIDAY_DIAS_ANTES)
        fim = dia_bf + pd.Timedelta(days=BLACK_FRIDAY_DIAS_DEPOIS)
        em_bf |= (datas >= ini) & (datas <= fim)

    linhas_vendas, linhas_demanda, estoque, fornecedores = [], [], [], []
    verdade = {"categorias": {}, "skus": {}}

    for nome_cat, cfg in CATEGORIAS.items():
        semanal = _semanal_normalizado(cfg["semanal"])
        mensal = np.array([cfg["mensal"].get(m, 1.0) for m in range(1, 13)])
        verdade["categorias"][nome_cat] = {
            "semanal": semanal,
            "mensal_normalizado": mensal / mensal.mean(),
            "black_friday": cfg["black_friday"],
            "lift": cfg["lift"],
        }
        for i in range(n_skus_por_categoria):
            sku = f"{nome_cat[:3].upper()}{i:03d}"
            sorteio = rng.random()
            intermitente = sorteio < fracao_intermitentes
            lancamento = fracao_intermitentes <= sorteio < fracao_intermitentes + fracao_lancamentos
            nivel = rng.uniform(0.1, 0.4) if intermitente else float(np.exp(rng.uniform(np.log(3), np.log(60))))
            crescimento = 0.0 if intermitente else rng.uniform(-0.3, 0.5)
            preco = round(float(rng.uniform(20, 300)), 2)

            esperado = (
                nivel
                * (1 + crescimento) ** anos
                * semanal[datas.dayofweek]
                * mensal[datas.month - 1]
                * np.where(em_bf, cfg["black_friday"], 1.0)
            )
            # Promoções: blocos de 3-5 dias a cada ~45 dias (60% dos SKUs).
            em_promo = np.zeros(dias, dtype=bool)
            if not intermitente and rng.random() < 0.6:
                t = int(rng.integers(5, 40))
                while t < dias:
                    em_promo[t : t + int(rng.integers(3, 6))] = True
                    t += int(rng.integers(35, 56))
                em_promo &= ~em_bf  # promoção própria fora da BF (efeitos separáveis)
            esperado = esperado * np.where(em_promo, cfg["lift"], 1.0)

            existe = np.ones(dias, dtype=bool)
            if lancamento:
                existe[: dias - int(rng.integers(150, 250))] = False
            demanda = np.where(existe, rng.poisson(esperado), 0).astype(float)

            ruptura = np.zeros(dias, dtype=bool)
            if rupturas_no_historico and not intermitente and rng.random() < 0.4:
                limite = dias - dias_finais_sem_ruptura - 20
                inicio_ruptura = int(rng.integers(max(limite - 300, 0), max(limite, 1)))
                ruptura[inicio_ruptura : inicio_ruptura + int(rng.integers(5, 16))] = True
                ruptura &= existe
            vendido = np.where(ruptura, 0.0, demanda)

            registrar = existe & ((vendido > 0) | ruptura)
            for t in np.flatnonzero(registrar):
                linhas_vendas.append(
                    (
                        datas[t],
                        sku,
                        "Shopee" if t % 2 else "Mercado Livre",
                        vendido[t],
                        round(preco * (0.8 if em_promo[t] else 1.0), 2),
                        bool(em_promo[t]),
                        bool(ruptura[t]),
                    )
                )
            for t in np.flatnonzero(existe):
                linhas_demanda.append((datas[t], sku, demanda[t]))

            lead_time = int(rng.integers(5, 31))
            estoque.append(
                {
                    "sku": sku,
                    "produto": f"{nome_cat} {i}",
                    "estoque_atual": int(nivel * 30),
                    "estoque_minimo": pd.NA,
                    "deposito": "Central",
                    "categoria": nome_cat,
                }
            )
            fornecedores.append(
                {
                    "sku": sku,
                    "fornecedor": f"Fornecedor {nome_cat}",
                    "lead_time_dias": lead_time,
                    "lead_time_maximo_dias": lead_time + int(rng.integers(0, 8)),
                    "quantidade_minima_pedido": int(rng.integers(1, 30)),
                    "custo_unitario": round(preco * 0.55, 2),
                    "ativo": True,
                }
            )
            verdade["skus"][sku] = {
                "categoria": nome_cat,
                "nivel": nivel,
                "crescimento_anual": crescimento,
                "intermitente": intermitente,
                "lancamento": lancamento,
                "dias_promocao": int(em_promo.sum()),
                "dias_ruptura": int(ruptura.sum()),
            }

    vendas = pd.DataFrame(
        linhas_vendas,
        columns=["data", "sku", "canal", "quantidade", "preco_unitario", "em_promocao", "em_ruptura"],
    )
    vendas["em_promocao"] = vendas["em_promocao"].astype("boolean")
    vendas["em_ruptura"] = vendas["em_ruptura"].astype("boolean")
    estoque_df = pd.DataFrame(estoque)
    estoque_df["estoque_minimo"] = estoque_df["estoque_minimo"].astype("Int64")
    return DadosSinteticos(
        vendas=vendas,
        estoque=estoque_df,
        fornecedores=pd.DataFrame(fornecedores),
        hoje=hoje,
        demanda=pd.DataFrame(linhas_demanda, columns=["data", "sku", "quantidade"]),
        verdade=verdade,
    )
