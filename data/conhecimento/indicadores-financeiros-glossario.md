# Indicadores Financeiros e Glossário — Base de Conhecimento do Alfred

## Markup vs margem: a diferença entre os dois

Markup e margem medem o lucro sobre bases diferentes. **Markup é calculado sobre o custo; margem é calculada sobre o preço de venda.** Confundir os dois é um dos erros mais comuns em precificação e faz a empresa lucrar menos do que imagina.

**Fórmulas:**

- `Markup (%) = (Preço de venda − Custo) ÷ Custo × 100`
- `Margem (%) = (Preço de venda − Custo) ÷ Preço de venda × 100`

**Conversão entre os dois:**

- `Margem = Markup ÷ (1 + Markup)`
- `Markup = Margem ÷ (1 − Margem)`

**Exemplo numérico:** produto com custo de R$ 50 vendido a R$ 100

- Markup = (100 − 50) ÷ 50 = **100%**
- Margem = (100 − 50) ÷ 100 = **50%**
- Mesmo lucro em R$ (R$ 50), percentuais diferentes.

**O erro comum:** o comprador quer 30% de margem e aplica 30% de markup.

- Custo: R$ 70 → preço = 70 × 1,30 = R$ 91
- Margem real = (91 − 70) ÷ 91 = **23,1%**, e não 30%
- Para ter margem de 30%: preço = 70 ÷ (1 − 0,30) = **R$ 100**

| Markup | Margem equivalente |
|---|---|
| 25% | 20,0% |
| 50% | 33,3% |
| 100% | 50,0% |
| 150% | 60,0% |
| 200% | 66,7% |

**Formação de preço em marketplace** (comissão e imposto são % do preço, não do custo):

`Preço = (Custo + Custos fixos por unidade) ÷ (1 − % comissão − % imposto − % margem desejada)`

**Exemplo:** custo R$ 40; tarifa fixa R$ 4; comissão 20%; imposto 6%; margem desejada 15%

- Preço = (40 + 4) ÷ (1 − 0,20 − 0,06 − 0,15) = 44 ÷ 0,59 = **R$ 74,58**
- Conferência: comissão R$ 14,92 + imposto R$ 4,47 + custo R$ 40 + tarifa R$ 4 = R$ 63,39 → lucro R$ 11,19 = 15,0% do preço ✓

---

## Margem de contribuição por SKU

A margem de contribuição (MC) é quanto sobra de cada venda depois de pagar todos os custos variáveis daquela venda. É o valor que "contribui" para pagar os custos fixos (aluguel, salários, sistemas) e gerar lucro. Em marketplace é o indicador mais importante por SKU, porque as taxas variam por canal e por faixa de preço.

**Fórmulas:**

- `MC unitária (R$) = Preço de venda − Custos variáveis unitários`
- `Custos variáveis = CMV + Comissão + Tarifa fixa/variável + Frete pago pelo vendedor + Impostos sobre a venda + Embalagem + Anúncios (ads)`
- `MC (%) = MC unitária ÷ Preço de venda × 100`
- `MC total do SKU = MC unitária × Unidades vendidas`

**Exemplo numérico:** o mesmo produto vendido a R$ 120 em dois canais (valores ilustrativos)

| Item | Mercado Livre (Clássico) | Shopee (CNPJ) |
|---|---|---|
| Preço de venda | R$ 120,00 | R$ 120,00 |
| CMV (custo do produto) | R$ 50,00 | R$ 50,00 |
| Comissão | 13% = R$ 15,60 | 14% = R$ 16,80 |
| Tarifa por unidade | R$ 6,50 | R$ 20,00 |
| Frete pago pelo vendedor | R$ 22,00 | incluído no programa |
| Imposto (6%) | R$ 7,20 | R$ 7,20 |
| Embalagem | R$ 2,00 | R$ 2,00 |
| Ads (5%) | R$ 6,00 | R$ 6,00 |
| **Total custos variáveis** | **R$ 109,30** | **R$ 102,00** |
| **MC unitária** | **R$ 10,70** | **R$ 18,00** |
| **MC %** | **8,9%** | **15,0%** |

Se o SKU vende 300 unidades por mês no Mercado Livre, a MC total no canal é 300 × R$ 10,70 = **R$ 3.210**.

**Uso nas compras:**

- SKUs com MC negativa não devem ser recomprados sem revisão de preço.
- Entre dois SKUs com a mesma urgência, priorizar o de maior MC total.
- Calcular a MC por canal: um SKU pode ser lucrativo na Shopee e dar prejuízo no Mercado Livre, ou o contrário.

---

## GMROI: retorno sobre o investimento em estoque

O GMROI (*Gross Margin Return on Inventory Investment*) mostra quantos reais de margem bruta cada real investido em estoque gera por ano. Junta rentabilidade (margem) e velocidade (giro) num número só.

**Fórmulas:**

- `GMROI = Margem bruta anual (R$) ÷ Estoque médio a custo (R$)`
- `Margem bruta = Faturamento líquido − CMV`
- Forma equivalente: `GMROI = Margem bruta % × (Faturamento ÷ Estoque médio a custo)`

**Exemplo numérico (empresa):**

- Faturamento anual: R$ 660.000; CMV: R$ 480.000 → margem bruta = R$ 180.000
- Estoque médio a custo: R$ 80.000
- GMROI = 180.000 ÷ 80.000 = **2,25**
- Conferência: (180.000 ÷ 660.000) × (660.000 ÷ 80.000) = 0,2727 × 8,25 = 2,25 ✓
- Leitura: cada R$ 1 investido em estoque gera R$ 2,25 de margem bruta por ano.

**Exemplo numérico (comparação entre SKUs):**

| SKU | Margem bruta anual | Estoque médio a custo | GMROI | Leitura |
|---|---|---|---|---|
| SKU-A | R$ 24.000 | R$ 6.000 | 4,0 | Excelente: priorizar compra |
| SKU-B | R$ 9.000 | R$ 15.000 | 0,6 | Ruim: capital mal aplicado, reduzir estoque |

**Referências de interpretação:**

| GMROI | Interpretação |
|---|---|
| Menor que 1,0 | O estoque rende menos margem do que custa: revisar |
| 1,0 a 2,0 | Aceitável |
| 2,0 a 3,0 | Bom |
| Acima de 3,0 | Excelente |

**Em marketplace:** usar a margem de contribuição (após comissões e frete) no lugar da margem bruta dá uma leitura mais realista do retorno.

---

## Capital de giro comprometido em compras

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

## Glossário de compras, estoque e e-commerce

| Termo | Definição |
|---|---|
| **SKU** (*Stock Keeping Unit*) | Código único que identifica cada variação vendável de um produto (cor, tamanho, voltagem). |
| **Lead time** | Tempo entre fazer o pedido ao fornecedor e o produto estar disponível para venda. |
| **MOQ** (*Minimum Order Quantity*) | Quantidade ou valor mínimo que o fornecedor aceita vender em um pedido. |
| **CMV** (Custo da Mercadoria Vendida) | Custo de compra das unidades que foram efetivamente vendidas no período. |
| **Ruptura** (*stockout*) | Situação em que o produto está sem estoque e deixa de ser vendido. |
| **Cobertura de estoque** | Número de dias que o estoque atual dura no ritmo médio de vendas. |
| **Giro de estoque** | Quantas vezes o estoque é vendido e reposto em um período (CMV ÷ estoque médio a custo). |
| **Estoque de segurança** | Quantidade extra mantida para absorver picos de demanda e atrasos de fornecedor. |
| **Ponto de reposição (ROP)** | Nível de estoque em que um novo pedido deve ser feito. |
| **Sell-through rate** | Percentual das unidades disponíveis que foram vendidas no período (vendidas ÷ (vendidas + estoque final)). |
| **Breakeven** (ponto de equilíbrio) | Volume de vendas em que a margem de contribuição total cobre exatamente os custos fixos, sem lucro nem prejuízo. |
| **Chargeback** | Contestação de uma compra feita pelo titular do cartão junto ao banco, que pode estornar o valor recebido pelo vendedor. |
| **Ticket médio** | Valor médio por pedido (faturamento ÷ número de pedidos). |
| **Full** (Mercado Livre) | Modalidade em que o estoque fica no centro de distribuição do Mercado Livre, que armazena, embala e envia os pedidos. |
| **Buy box** | Posição de destaque que define qual vendedor recebe a venda quando vários anunciam o mesmo produto. |
| **Dropshipping** | Modelo em que o fornecedor envia o produto direto ao cliente, sem a loja manter estoque. |
| **Estoque em trânsito** | Unidades já compradas que ainda não chegaram ao estoque disponível. |
| **Kit / combo** | SKU de venda composto por outros SKUs; cada venda consome estoque de todos os componentes. |
| **Curva ABC** | Classificação dos SKUs por participação no faturamento ou na margem (A = mais importantes). |
| **Frete CIF / FOB** | CIF: o fornecedor paga o frete até o comprador; FOB: o comprador paga o frete a partir do fornecedor. |

---

## Nossas regras específicas

- [ ] Qual a margem de contribuição mínima aceitável por SKU, e ela é diferente para Mercado Livre e Shopee?
- [ ] Qual o regime tributário da empresa e a alíquota média de imposto sobre as vendas?
- [ ] Qual o percentual médio gasto com anúncios (ads) por canal?
- [ ] Qual o custo médio de embalagem por pedido e o frete médio pago pelo vendedor no Mercado Livre?
- [ ] A empresa usa markup ou margem para precificar? Qual o valor alvo?
- [ ] Qual o GMROI mínimo aceitável abaixo do qual um SKU deve ter o estoque reduzido?
- [ ] Qual o limite de capital que pode ficar comprometido em estoque e pedidos em aberto?
- [ ] Qual o orçamento mensal de compras e quem aprova pedidos acima de qual valor?
