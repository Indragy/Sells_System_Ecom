---
id: excesso-x-ruptura
tema: estoque
marketplace: geral
fonte: texto próprio do Alfred (revisão de data/conhecimento/gestao-estoque.md)
licenca: proprietária (Alfred)
versao: 1
data: 2026-11-11
validade: 2027-11-11
---

# Estoque parado (excesso) vs risco de ruptura: como identificar

Estoque parado prende capital que poderia estar em produtos que vendem. Ruptura perde vendas e, em marketplace, derruba o posicionamento do anúncio. O Alfred deve classificar cada SKU em um dos status abaixo.

**Indicadores usados:**

- `Cobertura (dias) = Estoque disponível ÷ Demanda média diária`
- `Dias sem venda = data de hoje − data da última venda`
- `Sell-through (%) = Unidades vendidas no período ÷ (Unidades vendidas + Estoque final) × 100`

**Tabela de classificação (valores de referência, a empresa pode ajustar):**

| Status | Condição | Ação |
|---|---|---|
| Ruptura | Estoque disponível = 0 | Compra urgente; avaliar pausar anúncio |
| Crítico | Cobertura < Lead time | Compra urgente |
| Atenção | Estoque + em trânsito ≤ ROP | Incluir na próxima compra |
| Saudável | Entre ROP e cobertura máxima | Não comprar |
| Excesso | Cobertura > 90 dias (classe A/B) ou > 120 dias (classe C) | Não comprar; avaliar promoção |
| Parado | Sem venda há mais de 60 dias | Não comprar; sugerir liquidação ou kit |

**Exemplo numérico (4 SKUs, lead time de 10 dias para todos):**

| SKU | Estoque | Venda/dia | Cobertura | ROP | Dias sem venda | Status |
|---|---|---|---|---|---|---|
| SKU-01 | 0 | 12 | 0 dias | 156 | 3 | Ruptura |
| SKU-02 | 80 | 10 | 8 dias | 130 | 0 | Crítico (8 < 10) |
| SKU-05 | 900 | 4 | 225 dias | 52 | 1 | Excesso |
| SKU-09 | 150 | 0 | infinita | — | 95 | Parado |

**Custo da ruptura (venda perdida):**

`Margem perdida = Demanda média diária × Dias sem estoque × Margem de contribuição unitária`

Exemplo: SKU-01 ficou 7 dias sem estoque → 12 × 7 × R$ 18 = **R$ 1.512 de margem perdida**, sem contar a queda de ranqueamento do anúncio.

**Custo do excesso (capital parado):**

`Custo mensal do excesso = Unidades em excesso × Custo unitário × Custo de capital mensal`

Exemplo: SKU-05 tem 540 unidades acima da cobertura máxima de 90 dias (900 − 4 × 90). 540 × R$ 40 = R$ 21.600 parados × 2% ao mês = **R$ 432 por mês** de custo de oportunidade.

---
