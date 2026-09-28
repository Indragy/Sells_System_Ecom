# Gestão de Estoque — Base de Conhecimento do Alfred

## Curva ABC: classificação de SKUs por importância no faturamento

A Curva ABC ordena os SKUs pela participação no faturamento (ou na margem de contribuição) e os separa em três classes. Serve para decidir onde concentrar atenção, capital e estoque de segurança.

**Critérios de corte (padrão de mercado, princípio de Pareto):**

| Classe | Faturamento acumulado | Perfil típico |
|---|---|---|
| A | até 80% | ~20% dos SKUs; não podem faltar |
| B | de 80% a 95% | ~30% dos SKUs; atenção moderada |
| C | de 95% a 100% | ~50% dos SKUs; baixo impacto individual |

**Fórmulas:**

- `Participação do SKU (%) = Faturamento do SKU ÷ Faturamento total × 100`
- `Participação acumulada (%) = soma das participações do 1º SKU até o SKU atual, com os SKUs ordenados do maior para o menor faturamento`

**Passo a passo:**

1. Somar o faturamento de cada SKU no período (padrão: últimos 90 dias).
2. Ordenar do maior para o menor.
3. Calcular a participação e a participação acumulada.
4. Classificar pelo acumulado.

**Exemplo numérico (loja com faturamento de R$ 100.000 em 90 dias):**

| SKU | Faturamento (R$) | Participação | Acumulado | Classe |
|---|---|---|---|---|
| SKU-01 | 32.000 | 32,0% | 32,0% | A |
| SKU-02 | 24.000 | 24,0% | 56,0% | A |
| SKU-03 | 15.000 | 15,0% | 71,0% | A |
| SKU-04 | 9.000 | 9,0% | 80,0% | A |
| SKU-05 | 6.000 | 6,0% | 86,0% | B |
| SKU-06 | 5.000 | 5,0% | 91,0% | B |
| SKU-07 | 4.000 | 4,0% | 95,0% | B |
| SKU-08 | 2.500 | 2,5% | 97,5% | C |
| SKU-09 | 1.500 | 1,5% | 99,0% | C |
| SKU-10 | 1.000 | 1,0% | 100,0% | C |

Resultado: 4 SKUs (40% do mix) geram 80% do faturamento e são classe A.

**Variação por margem:** a mesma lógica pode usar a margem de contribuição em R$ no lugar do faturamento. Em marketplace isso é recomendado, porque um SKU com alto faturamento e margem baixa (comissão e frete altos) pode gerar pouco lucro.

---

## Curva XYZ: classificação de SKUs pela previsibilidade da demanda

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

## Matriz ABC/XYZ: política de estoque combinando valor e previsibilidade

A matriz cruza a Curva ABC (importância no faturamento) com a Curva XYZ (previsibilidade da demanda) e gera 9 grupos, cada um com uma política de estoque diferente.

| | **X (estável)** | **Y (oscilante)** | **Z (errático)** |
|---|---|---|---|
| **A (alto valor)** | **AX:** reposição automática e frequente, estoque de segurança baixo, nunca faltar | **AY:** estoque de segurança médio, revisar previsão toda semana | **AZ:** estoque de segurança alto ou compra sob demanda, acompanhamento manual |
| **B (médio valor)** | **BX:** reposição automática, lotes maiores | **BY:** revisão quinzenal | **BZ:** estoque de segurança moderado, evitar lotes grandes |
| **C (baixo valor)** | **CX:** lotes grandes e pouco frequentes (reduz custo de pedido) | **CY:** estoque mínimo | **CZ:** candidato a descontinuar ou comprar só sob encomenda |

**Exemplo de aplicação:**

- SKU-01 é classe A (32% do faturamento) e classe X (CV = 0,08) → **AX**: reposição semanal automática, com meta de ruptura zero.
- SKU-09 é classe C (1,5% do faturamento) e classe Z (CV = 1,16) → **CZ**: não manter estoque de segurança; avaliar se continua no mix.

**Regra prática:** AX e AY recebem prioridade máxima em qualquer sugestão de compra. CZ nunca recebe compra grande sem aprovação humana.

---

## Ponto de reposição (ROP): quando fazer um novo pedido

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

## Estoque de segurança (safety stock): proteção contra variação de demanda e atraso

O estoque de segurança é a quantidade extra mantida para absorver picos de venda e atrasos do fornecedor sem ruptura. Existem três fórmulas, da mais simples para a mais precisa.

### Fórmula 1: por dias de cobertura (mais simples)

`ES = Demanda média diária × Dias de segurança`

**Exemplo:** 12 unidades/dia × 3 dias de segurança = **36 unidades**.

### Fórmula 2: pela diferença entre o pior caso e o caso médio

`ES = (Demanda máxima diária × Lead time máximo) − (Demanda média diária × Lead time médio)`

**Exemplo:**

- Demanda máxima diária: 18 unidades; lead time máximo: 14 dias
- Demanda média diária: 12 unidades; lead time médio: 10 dias
- ES = (18 × 14) − (12 × 10) = 252 − 120 = **132 unidades**

Essa fórmula tende a superestimar o ES, porque supõe que o pico de demanda e o maior atraso acontecem ao mesmo tempo.

### Fórmula 3: estatística, por nível de serviço (mais precisa)

Quando só a demanda varia:

`ES = Z × σd × √LT`

Quando a demanda e o lead time variam:

`ES = Z × √( LT × σd² + d² × σLT² )`

- **Z:** fator do nível de serviço desejado (probabilidade de não faltar produto no ciclo)
- **σd:** desvio padrão da demanda diária
- **LT:** lead time médio em dias
- **d:** demanda média diária
- **σLT:** desvio padrão do lead time em dias

| Nível de serviço | Z |
|---|---|
| 80% | 0,84 |
| 90% | 1,28 |
| 95% | 1,65 |
| 97,5% | 1,96 |
| 99% | 2,33 |

**Exemplo (só demanda varia):** Z = 1,65 (95%), σd = 4 un/dia, LT = 10 dias

- ES = 1,65 × 4 × √10 = 1,65 × 4 × 3,162 = 20,87 → **21 unidades**

**Exemplo (demanda e lead time variam):** Z = 1,65, σd = 4, LT = 10, d = 12, σLT = 2 dias

- LT × σd² = 10 × 16 = 160
- d² × σLT² = 144 × 4 = 576
- ES = 1,65 × √(160 + 576) = 1,65 × √736 = 1,65 × 27,13 = 44,76 → **45 unidades**

**Leitura:** a variação do lead time (fornecedor que atrasa) mais que dobrou o estoque de segurança necessário. Fornecedor pouco confiável custa capital parado.

**Nível de serviço recomendado por classe:** A = 95% a 98%; B = 90% a 95%; C = 80% a 90%.

---

## Lote econômico de compra (EOQ): quantidade ideal por pedido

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

## Giro de estoque e dias de cobertura

O giro mostra quantas vezes o estoque é vendido e reposto num período. Os dias de cobertura mostram por quantos dias o estoque atual dura no ritmo de vendas atual.

### Giro de estoque (visão da empresa ou da categoria)

`Estoque médio = (Estoque inicial a custo + Estoque final a custo) ÷ 2`

`Giro = CMV do período ÷ Estoque médio a custo`

`Dias de estoque (DOI) = Dias do período ÷ Giro`

**Exemplo numérico (ano):**

- Estoque inicial: R$ 70.000; estoque final: R$ 90.000 → estoque médio = R$ 80.000
- CMV (custo da mercadoria vendida) no ano: R$ 480.000
- Giro = 480.000 ÷ 80.000 = **6 vezes ao ano**
- DOI = 365 ÷ 6 = **60,8 dias**

**Leitura:** em média, o estoque leva cerca de 61 dias para ser vendido. Giro maior significa menos capital parado.

### Dias de cobertura (visão por SKU)

`Dias de cobertura = (Estoque disponível + Pedidos em trânsito) ÷ Demanda média diária`

**Exemplo numérico:**

- Estoque disponível: 300 unidades; em trânsito: 0
- Demanda média diária: 12 unidades
- Cobertura = 300 ÷ 12 = **25 dias**

**Leitura:** se o lead time do fornecedor é 10 dias, há folga. Se o lead time é 30 dias, o SKU já está em risco de ruptura.

**Cuidado:** sempre usar CMV (a custo) no giro, nunca faturamento (a preço de venda), senão o giro fica inflado.

---

## Estoque parado (excesso) vs risco de ruptura: como identificar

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

## Nossas regras específicas

- [ ] Qual critério a empresa usa na Curva ABC: faturamento, margem de contribuição ou quantidade? E qual o período de análise (30, 60 ou 90 dias)?
- [ ] Quais os percentuais de corte de A, B e C usados pela empresa (ex.: 80% / 95% / 100%)?
- [ ] Qual o número de dias de estoque de segurança (ou nível de serviço) usado para itens classe A, B e C?
- [ ] Qual a cobertura mínima, ideal e máxima (em dias) para cada classe?
- [ ] Qual o lead time real médio dos principais fornecedores, incluindo o tempo de envio ao Full?
- [ ] A partir de quantos dias sem venda um SKU é considerado parado? E o que a empresa faz com ele (promoção, kit, liquidação)?
- [ ] Qual o custo estimado para fazer um pedido (S) e a taxa anual de manutenção de estoque (H) usados pela empresa?
- [ ] Qual o capital máximo que a empresa aceita manter imobilizado em estoque?
