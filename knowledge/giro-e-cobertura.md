---
id: giro-e-cobertura
tema: estoque
marketplace: geral
fonte: texto próprio do Alfred (revisão de data/conhecimento/gestao-estoque.md)
licenca: proprietária (Alfred)
versao: 1
data: 2026-11-11
validade: 2027-11-11
---

# Giro de estoque e dias de cobertura

O giro mostra quantas vezes o estoque é vendido e reposto num período. Os dias de cobertura mostram por quantos dias o estoque atual dura no ritmo de vendas atual.

## Giro de estoque (visão da empresa ou da categoria)

`Estoque médio = (Estoque inicial a custo + Estoque final a custo) ÷ 2`

`Giro = CMV do período ÷ Estoque médio a custo`

`Dias de estoque (DOI) = Dias do período ÷ Giro`

**Exemplo numérico (ano):**

- Estoque inicial: R$ 70.000; estoque final: R$ 90.000 → estoque médio = R$ 80.000
- CMV (custo da mercadoria vendida) no ano: R$ 480.000
- Giro = 480.000 ÷ 80.000 = **6 vezes ao ano**
- DOI = 365 ÷ 6 = **60,8 dias**

**Leitura:** em média, o estoque leva cerca de 61 dias para ser vendido. Giro maior significa menos capital parado.

## Dias de cobertura (visão por SKU)

`Dias de cobertura = (Estoque disponível + Pedidos em trânsito) ÷ Demanda média diária`

**Exemplo numérico:**

- Estoque disponível: 300 unidades; em trânsito: 0
- Demanda média diária: 12 unidades
- Cobertura = 300 ÷ 12 = **25 dias**

**Leitura:** se o lead time do fornecedor é 10 dias, há folga. Se o lead time é 30 dias, o SKU já está em risco de ruptura.

**Cuidado:** sempre usar CMV (a custo) no giro, nunca faturamento (a preço de venda), senão o giro fica inflado.

---
