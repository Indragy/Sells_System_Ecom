---
id: capital-de-giro
tema: financeiro
marketplace: geral
fonte: texto próprio do Alfred (revisão de data/conhecimento/indicadores-financeiros-glossario.md)
licenca: proprietária (Alfred)
versao: 1
data: 2026-11-11
validade: 2027-11-11
---

# Capital de giro comprometido em compras

É o dinheiro da empresa que está preso em estoque e em pedidos já feitos a fornecedores. Controlar esse valor evita que uma compra grande deixe a empresa sem caixa para repor os SKUs classe A.

**Fórmulas:**

- `Capital comprometido = Estoque atual a custo + Pedidos em aberto a custo (feitos e ainda não recebidos)`
- `Folga para novas compras = Limite de capital em estoque − Capital comprometido`
- `Necessidade de capital de giro para estoque = CMV diário × Ciclo financeiro`
- `Ciclo financeiro = Prazo médio de estocagem + Prazo médio de recebimento − Prazo médio de pagamento`

**Exemplo numérico 1 (folga para comprar):**

- Estoque atual a custo: R$ 80.000
- Pedidos em aberto: R$ 25.000
- Capital comprometido = 80.000 + 25.000 = **R$ 105.000**
- Limite definido pela empresa: R$ 120.000
- Folga = 120.000 − 105.000 = **R$ 15.000** disponíveis para novas compras

**Exemplo numérico 2 (necessidade de capital de giro):**

- CMV anual: R$ 480.000 → CMV diário = 480.000 ÷ 365 = R$ 1.315
- Prazo médio de estocagem: 60 dias; de recebimento (repasse do marketplace): 14 dias; de pagamento ao fornecedor: 30 dias
- Ciclo financeiro = 60 + 14 − 30 = 44 dias
- Necessidade = 1.315 × 44 = **R$ 57.860** de capital próprio financiando a operação

**Exemplo numérico 3 (cronograma de desembolso):**

- Pedido de R$ 30.000 pago em 30/60/90 dias → R$ 10.000 saem do caixa em cada um dos próximos 3 meses
- O Alfred deve somar essas parcelas às de outros pedidos em aberto para mostrar o desembolso mensal previsto.

**Regras práticas:**

- Se as compras sugeridas passam da folga, cortar pela prioridade (classe C antes de B, B antes de A) e informar o que ficou de fora.
- Reduzir o prazo de estocagem (giro maior) ou aumentar o prazo de pagamento libera capital de giro sem precisar de empréstimo.

---
