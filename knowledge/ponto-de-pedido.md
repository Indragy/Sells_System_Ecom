---
id: ponto-de-pedido
tema: estoque
marketplace: geral
fonte: texto próprio do Alfred (revisão de data/conhecimento/gestao-estoque.md)
licenca: proprietária (Alfred)
versao: 1
data: 2026-11-11
validade: 2027-11-11
---

# Ponto de reposição (ROP): quando fazer um novo pedido

O Ponto de Reposição (ROP, *Reorder Point*) é o nível de estoque em que um novo pedido precisa ser feito para a mercadoria chegar antes de o estoque acabar.

**Fórmula:**

`ROP = (Demanda média diária × Lead time em dias) + Estoque de segurança`

- **Demanda média diária:** unidades vendidas por dia em todos os canais somados (Mercado Livre + Shopee + outros, quando o estoque é compartilhado).
- **Lead time:** dias entre fazer o pedido e o produto estar disponível para venda. Inclui produção, transporte, conferência e, se for o caso, envio ao Full.
- **Estoque de segurança:** colchão para variações de demanda e atraso (ver seção "Estoque de segurança").

**Exemplo numérico:**

- Demanda média diária: 12 unidades
- Lead time do fornecedor: 10 dias
- Estoque de segurança: 36 unidades
- ROP = (12 × 10) + 36 = 120 + 36 = **156 unidades**

**Interpretação:** quando o estoque disponível do SKU chegar a 156 unidades, o pedido deve ser feito. Nos 10 dias de espera, a loja vende cerca de 120 unidades e sobram 36 de segurança quando a mercadoria chega.

**Cuidados:**

- Usar o estoque disponível **mais** os pedidos em trânsito ao comparar com o ROP, para não pedir em duplicidade.
- Usar o lead time **real** (média histórica), não o prometido pelo fornecedor.

---
