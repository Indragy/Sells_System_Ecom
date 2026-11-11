---
id: compra-maior-x-capital-parado
tema: compras
marketplace: geral
fonte: texto próprio do Alfred (revisão de data/conhecimento/compras-fornecedores-marketplace.md)
licenca: proprietária (Alfred)
versao: 1
data: 2026-11-11
validade: 2027-11-11
---

# Trade-off entre preço unitário menor (compra maior) e capital parado em estoque

Comprar mais para ganhar desconto só vale se a economia no preço for maior que o custo de manter o estoque extra por mais tempo.

**Fórmulas:**

`Economia do desconto = Quantidade maior × (Preço normal − Preço com desconto)`

`Custo de manutenção = Estoque médio a custo × Taxa de manutenção mensal × Meses`

`Estoque médio = Quantidade comprada ÷ 2` (supondo venda uniforme)

`Ganho líquido = Economia do desconto − (Custo de manutenção da opção grande − Custo de manutenção da opção pequena)`

**Exemplo numérico:**

- Demanda: 10 unidades/dia (300 por mês)
- Taxa de manutenção: 2,5% ao mês (custo de capital + armazenagem + risco de avaria/obsolescência)
- **Opção A:** comprar 300 unidades por mês a R$ 40 (cobre 30 dias), três vezes em 90 dias
- **Opção B:** comprar 900 unidades de uma vez a R$ 37 (desconto de 7,5%, cobre 90 dias)

| Item | Opção A (3 × 300 un) | Opção B (1 × 900 un) |
|---|---|---|
| Custo total da mercadoria | 900 × 40 = R$ 36.000 | 900 × 37 = R$ 33.300 |
| Estoque médio a custo | 150 × 40 = R$ 6.000 | 450 × 37 = R$ 16.650 |
| Custo de manutenção em 3 meses | 6.000 × 2,5% × 3 = R$ 450 | 16.650 × 2,5% × 3 = R$ 1.249 |
| Desembolso inicial | R$ 12.000 | R$ 33.300 |

- Economia do desconto = 900 × (40 − 37) = R$ 2.700
- Custo extra de manutenção = 1.249 − 450 = R$ 799
- **Ganho líquido = 2.700 − 799 = R$ 1.901 → a Opção B compensa**

**Quando NÃO compensa, mesmo com ganho no papel:**

- SKU classe Z (demanda errática): o risco de encalhe não está na conta.
- SKU com tendência de queda ou perto de sair de linha.
- Caixa insuficiente: o desembolso de R$ 33.300 pode faltar para repor SKUs classe A.
- A cobertura resultante passa da cobertura máxima da classe.

**Regra de bolso:** o desconto vale se `Desconto % > Taxa de manutenção mensal × Meses extras de cobertura ÷ 2`. No exemplo: 7,5% > 2,5% × 2 meses extras ÷ 2 = 2,5% → compensa.

---
