---
id: lote-economico-eoq
tema: estoque
marketplace: geral
fonte: texto próprio do Alfred (revisão de data/conhecimento/gestao-estoque.md)
licenca: proprietária (Alfred)
versao: 1
data: 2026-11-11
validade: 2027-11-11
---

# Lote econômico de compra (EOQ): quantidade ideal por pedido

O Lote Econômico de Compra (EOQ, *Economic Order Quantity*) é a quantidade por pedido que minimiza a soma do custo de fazer pedidos com o custo de manter estoque.

**Fórmula:**

`EOQ = √( 2 × D × S ÷ H )`

- **D:** demanda anual em unidades
- **S:** custo fixo de fazer um pedido (tempo do comprador, frete fixo, conferência, emissão de nota), em R$ por pedido
- **H:** custo de manter uma unidade em estoque por um ano, em R$. Normalmente `H = Custo unitário × Taxa anual de manutenção` (taxa típica: 20% a 30% ao ano, somando custo de capital, armazenagem, seguro e perdas)

**Exemplo numérico:**

- Demanda: 12 unidades/dia × 365 = D = 4.380 unidades/ano
- Custo por pedido: S = R$ 80
- Custo unitário: R$ 40; taxa de manutenção: 25% ao ano → H = 40 × 0,25 = R$ 10 por unidade/ano
- EOQ = √(2 × 4.380 × 80 ÷ 10) = √70.080 = 264,7 → **265 unidades por pedido**

**Verificação:**

- Pedidos por ano: 4.380 ÷ 265 = 16,5 pedidos (um a cada ~22 dias)
- Custo anual de pedir: 16,5 × R$ 80 = R$ 1.322
- Custo anual de manter: (265 ÷ 2) × R$ 10 = R$ 1.325
- No EOQ os dois custos ficam praticamente iguais, e esse é o ponto de custo total mínimo.

**Limitações práticas:**

- Se o fornecedor exige MOQ maior que o EOQ, prevalece o MOQ.
- Se há desconto por volume, comparar o custo total com e sem desconto (ver "Trade-off preço unitário vs capital parado" em compras-fornecedores-marketplace.md).
- O EOQ supõe demanda estável; funciona bem para SKUs X, mal para SKUs Z.
- Arredondar para o múltiplo de caixa do fornecedor.

---
