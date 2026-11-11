---
id: curva-xyz
tema: estoque
marketplace: geral
fonte: texto próprio do Alfred (revisão de data/conhecimento/gestao-estoque.md)
licenca: proprietária (Alfred)
versao: 1
data: 2026-11-11
validade: 2027-11-11
---

# Curva XYZ: classificação de SKUs pela previsibilidade da demanda

A Curva XYZ classifica os SKUs pela variabilidade das vendas ao longo do tempo. Serve para saber quanto dá para confiar na previsão de demanda de cada SKU.

**Fórmula (coeficiente de variação):**

- `Média (μ) = soma das vendas dos períodos ÷ número de períodos`
- `Desvio padrão (σ) = √[ soma de (venda do período − μ)² ÷ número de períodos ]`
- `CV = σ ÷ μ`

**Critérios de corte (usando vendas semanais):**

| Classe | CV | Significado |
|---|---|---|
| X | CV ≤ 0,5 | Demanda estável e previsível |
| Y | 0,5 < CV ≤ 1,0 | Demanda com oscilação moderada (tendência ou sazonalidade) |
| Z | CV > 1,0 | Demanda errática, difícil de prever |

**Exemplo numérico 1 (SKU estável), vendas de 8 semanas: 40, 45, 38, 42, 50, 44, 41, 40**

- μ = 340 ÷ 8 = 42,5 unidades/semana
- Soma dos quadrados dos desvios = 6,25 + 6,25 + 20,25 + 0,25 + 56,25 + 2,25 + 2,25 + 6,25 = 100
- σ = √(100 ÷ 8) = √12,5 = 3,54
- CV = 3,54 ÷ 42,5 = **0,08 → classe X**

**Exemplo numérico 2 (SKU errático), vendas de 8 semanas: 5, 0, 22, 3, 0, 30, 2, 10**

- μ = 72 ÷ 8 = 9 unidades/semana
- Soma dos quadrados dos desvios = 16 + 81 + 169 + 36 + 81 + 441 + 49 + 1 = 874
- σ = √(874 ÷ 8) = √109,25 = 10,45
- CV = 10,45 ÷ 9 = **1,16 → classe Z**

**Cuidados:**

- Excluir da conta as semanas em que o SKU estava sem estoque. Venda zero por ruptura não é demanda zero.
- Usar no mínimo 8 a 12 períodos. SKUs com menos histórico devem ser tratados como "sem classificação XYZ".

---
