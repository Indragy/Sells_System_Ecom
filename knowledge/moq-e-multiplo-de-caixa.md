---
id: moq-e-multiplo-de-caixa
tema: compras
marketplace: geral
fonte: texto próprio do Alfred (revisão de data/conhecimento/compras-fornecedores-marketplace.md)
licenca: proprietária (Alfred)
versao: 1
data: 2026-11-11
validade: 2027-11-11
---

# Negociação de MOQ (quantidade mínima de pedido) com fornecedores

MOQ (*Minimum Order Quantity*) é a menor quantidade, ou o menor valor em R$, que o fornecedor aceita vender num pedido. Um MOQ alto obriga a loja a comprar mais do que precisa e gera estoque parado.

**Fórmula para avaliar se o MOQ é aceitável:**

`Cobertura gerada pelo MOQ (dias) = MOQ ÷ Demanda média diária`

Se a cobertura gerada passar da cobertura máxima da classe do SKU, o MOQ precisa ser negociado ou contornado.

**Exemplo numérico:**

- MOQ do fornecedor: 600 unidades
- Demanda média diária: 8 unidades
- Cobertura gerada = 600 ÷ 8 = **75 dias**
- Cobertura máxima definida para esse SKU (classe B): 60 dias → o MOQ gera 15 dias de excesso (120 unidades)

**Estratégias de negociação e contorno:**

| Estratégia | Como funciona | Quando usar |
|---|---|---|
| MOQ em R$ em vez de unidades | Pedir que o mínimo valha para o pedido total (mix de SKUs), não por SKU | Fornecedor que vende vários SKUs da loja |
| Consolidar SKUs | Juntar vários SKUs do mesmo fornecedor no mesmo pedido para atingir o mínimo | Sempre que possível |
| Pagar acréscimo pequeno | Aceitar preço unitário 2% a 5% maior para comprar abaixo do MOQ | Quando o custo do excesso é maior que o acréscimo |
| Entregas parceladas | Fechar o MOQ, mas receber (e pagar) em 2 ou 3 entregas | Fornecedor com estoque próprio |
| Pedido de teste | Negociar MOQ reduzido na primeira compra de um SKU novo | Produtos em teste |
| Contrato de volume anual | Comprometer volume anual em troca de MOQ menor por pedido | SKUs classe A estáveis (AX) |

---
