"""Gera 3 relatórios completos do Alfred com dados realistas (fictícios, gerados
por regra fixa e semente fixa — reproduzíveis) e mede o tempo de cada um.

Os relatórios saem SEM a parte de IA (este ambiente não tem chave da
Anthropic): são os documentos que o chat do Alfred entrega para baixar
(compras, estoque, vendas), com todos os números do código. Serve de evidência para cálculo,
estrutura e desempenho — não para a redação da IA.

Uso:  python avaliacao/gerar_relatorios_teste.py
"""
from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))
os.environ.pop("ANTHROPIC_API_KEY", None)  # garante o modo sem IA (sem custo)

import ai_report  # noqa: E402
from analysis import analisar_skus  # noqa: E402
from ingest import carregar_dados  # noqa: E402

HOJE = pd.Timestamp("2026-11-01")
SAIDA = Path(__file__).parent / "relatorios_teste"
CATEGORIAS = ["Eletrônicos", "Casa", "Beleza", "Brinquedos", "Ferramentas"]


def gerar(n_skus: int, dias: int, semente: int, perfil: str):
    rng = np.random.default_rng(semente)
    vendas, estoque, fornecedores = [], [], []
    for i in range(n_skus):
        sku = f"SKU{i + 1:04d}"
        base = float(rng.choice([0.0, 0.3, 1, 2, 4, 8, 15], p=[0.06, 0.14, 0.2, 0.2, 0.2, 0.12, 0.08]))
        tendencia = rng.choice([-0.4, 0.0, 0.0, 0.5])  # variação total no período
        preco = float(np.round(rng.uniform(25, 400), 2))
        custo = float(np.round(preco * rng.uniform(0.35, 0.6), 2))
        for d in range(dias):
            fator = 1 + tendencia * (d / dias)
            if perfil == "temporada" and d > dias - 21:
                fator *= 1.8  # pico de fim de ano nas últimas 3 semanas
            qtd = rng.poisson(max(base * fator, 0))
            if qtd:
                data = (HOJE - pd.Timedelta(days=dias - d)).date().isoformat()
                ml = rng.binomial(qtd, 0.6)
                for canal, q in (("Mercado Livre", ml), ("Shopee", qtd - ml)):
                    if q:
                        vendas.append({"data": data, "id_pedido": f"{sku}-{d}-{canal[:2]}", "sku": sku, "canal": canal,
                                       "quantidade": int(q), "preco_unitario": preco,
                                       "status_pedido": rng.choice(["Entregue"] * 19 + ["Cancelado"]),
                                       "em_promocao": "nao"})
        cobertura_alvo = rng.choice([3, 10, 20, 35, 90, 200]) if perfil != "temporada" else rng.choice([2, 6, 12, 25])
        estoque.append({"sku": sku, "produto": f"Produto {i + 1}", "estoque_atual": int(base * cobertura_alvo),
                        "estoque_minimo": "", "deposito": "Central", "categoria": CATEGORIAS[i % len(CATEGORIAS)]})
        n_forn = int(rng.choice([1, 1, 2, 3]))
        for f in range(n_forn):
            lt = int(rng.choice([7, 15, 25, 45, 60]))  # 45/60 = importação
            fornecedores.append({"sku": sku, "fornecedor": f"Fornecedor {chr(65 + (i + f) % 8)}", "lead_time_dias": lt,
                                 "lead_time_maximo_dias": int(lt * rng.uniform(1.1, 1.6)),
                                 "quantidade_minima_pedido": int(rng.choice([10, 50, 100, 500])),
                                 "custo_unitario": float(np.round(custo * rng.uniform(0.9, 1.15), 2)), "ativo": "sim"})
    return vendas, estoque, fornecedores


CENARIOS = [
    ("R1_loja_pequena", "Loja pequena: 25 SKUs, 120 dias, 2 canais", 25, 120, 11, "normal"),
    ("R2_operacao_media", "Operação média: 400 SKUs, 180 dias, 2 canais", 400, 180, 22, "normal"),
    ("R3_temporada_ruptura", "Fim de ano com estoque curto: 60 SKUs, 120 dias", 60, 120, 33, "temporada"),
]


def main():
    SAIDA.mkdir(exist_ok=True)
    linhas_resumo = []
    for codigo, descricao, n, dias, semente, perfil in CENARIOS:
        vendas, estoque, fornecedores = gerar(n, dias, semente, perfil)
        with tempfile.TemporaryDirectory() as d:
            caminhos = []
            for nome, dados in (("vendas", vendas), ("estoque", estoque), ("fornecedores", fornecedores)):
                c = Path(d) / f"{nome}.csv"
                pd.DataFrame(dados).to_csv(c, index=False)
                caminhos.append(c)
            inicio = time.perf_counter()
            carregados = carregar_dados(*caminhos)
            resultado = analisar_skus(carregados.vendas, carregados.estoque, carregados.fornecedores, hoje=HOJE)
            # Mesmo caminho do chat: os documentos que o usuário baixa (compras,
            # estoque, vendas). `gerar_relatorio_markdown` sem chave QUEBRA com
            # produto parado (cobertura vazia) — achado registrado na avaliação.
            documentos = ai_report._construir_documentos(ai_report.montar_payload(resultado, HOJE))
            relatorio = "\n\n---\n\n".join(documentos.values())
            segundos = time.perf_counter() - inicio
        r = resultado.resumo
        cabecalho = (
            f"<!-- Relatório de TESTE gerado pelo Alfred SEM a parte de IA (modo sem chave). "
            f"Dados fictícios: {descricao}; semente {semente}; referência {HOJE.date()}. "
            f"Tempo de geração: {segundos:.1f} s. -->\n\n"
        )
        (SAIDA / f"{codigo}.md").write_text(cabecalho + relatorio, encoding="utf-8")
        contagem = r["urgencia"].value_counts().to_dict()
        linhas_resumo.append(
            f"| {codigo} | {descricao} | {len(vendas)} | {segundos:.1f} s | "
            + ", ".join(f"{k}: {v}" for k, v in contagem.items())
            + f" | R$ {r['custo_estimado_compra'].sum():,.2f} | {len(carregados.avisos)} |"
        )
        print(codigo, f"{segundos:.1f}s", contagem)
    (SAIDA / "LEIA-ME.md").write_text(
        "# Relatórios de teste do Alfred\n\nGerados por `avaliacao/gerar_relatorios_teste.py` com dados fictícios "
        "reproduzíveis. **Sem a parte de IA**: este ambiente não tem chave da Anthropic, então o Alfred usou o "
        "modo sem chave. Todos os números vêm do código.\n\n"
        "| Relatório | Cenário | Linhas de venda | Tempo | SKUs por urgência | Compra sugerida total | Avisos de dados |\n"
        "|---|---|---|---|---|---|---|\n" + "\n".join(linhas_resumo) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
