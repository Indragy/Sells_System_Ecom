# Compras, Fornecedores e Marketplace — Base de Conhecimento do Alfred

## Negociação de MOQ (quantidade mínima de pedido) com fornecedores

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

## Condições de pagamento com fornecedores: prazo, desconto à vista e ciclo financeiro

A condição de pagamento define quando o dinheiro sai do caixa. Prazos maiores com o fornecedor financiam o estoque sem custo, enquanto o marketplace demora para repassar o dinheiro da venda.

### Custo implícito do desconto à vista

`Taxa implícita do período = Desconto ÷ (1 − Desconto)`

**Exemplo:** fornecedor oferece 3% de desconto à vista ou pagamento em 30 dias.

- Taxa implícita = 0,03 ÷ 0,97 = **3,09% em 30 dias**
- Se o custo de capital da empresa (juros do capital de giro, rendimento do caixa) for menor que 3,09% ao mês, **vale pagar à vista**.
- Se a empresa precisaria pegar empréstimo a 4% ao mês para pagar à vista, **vale usar o prazo**.

### Ciclo financeiro

`Ciclo financeiro (dias) = PME + PMR − PMP`

- **PME:** prazo médio de estocagem (dias que o produto fica parado até vender)
- **PMR:** prazo médio de recebimento (dias entre a venda e o repasse do marketplace)
- **PMP:** prazo médio de pagamento ao fornecedor

**Exemplo:** PME = 45 dias; PMR = 15 dias; PMP = 30 dias

- Ciclo financeiro = 45 + 15 − 30 = **30 dias**
- Leitura: a empresa financia cada compra com caixa próprio por 30 dias. Se negociar PMP de 60 dias, o ciclo cai para 0 e o fornecedor passa a financiar o estoque.

**Condições que vale pedir ao fornecedor:** prazo 30/60/90 dias, desconto à vista, desconto por pagamento via PIX, frete CIF (pago pelo fornecedor), bonificação em unidades em vez de desconto.

---

## Risco de fornecedor único vs diversificação de fornecedores

Depender de um único fornecedor para SKUs importantes expõe a loja a ruptura se esse fornecedor atrasar, subir preço, falir ou entrar em férias coletivas.

**Fórmulas:**

`Concentração do fornecedor (%) = Compras com o fornecedor ÷ Compras totais × 100`

`Margem em risco = Margem de contribuição mensal dos SKUs que só esse fornecedor atende × (Dias de interrupção ÷ 30)`

**Exemplo numérico:**

- Compras com o Fornecedor A: R$ 70.000 de R$ 100.000 no trimestre → concentração = **70%**
- SKUs que só o Fornecedor A atende faturam R$ 60.000/mês com margem de contribuição de 20% → margem mensal de R$ 12.000
- Se o fornecedor parar por 30 dias: margem em risco = 12.000 × (30 ÷ 30) = **R$ 12.000**, mais a queda de ranqueamento dos anúncios

**Classificação de risco (referência):**

| Concentração em um fornecedor | Risco |
|---|---|
| Até 30% | Baixo |
| 30% a 50% | Moderado |
| Acima de 50% | Alto |

**Estratégias:**

| Estratégia | Descrição | Custo |
|---|---|---|
| Fornecedor alternativo homologado | Ter um segundo fornecedor testado, mesmo comprando pouco dele | Preço um pouco maior e pedidos menores |
| Divisão 70/30 | 70% do volume no principal (melhor preço) e 30% no secundário | Perde parte do desconto por volume |
| Estoque de segurança maior | Aumentar dias de segurança dos SKUs com fonte única | Capital parado extra |
| Antecipar compras | Comprar antes de férias coletivas e datas de pico do fornecedor | Capital parado temporário |

**Regra prática:** SKUs classe A com fornecedor único devem ter estoque de segurança maior e um alternativo mapeado, mesmo que ainda não homologado.

---

## Trade-off entre preço unitário menor (compra maior) e capital parado em estoque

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

## Sazonalidade em e-commerce: como ajustar a previsão de compra

Sazonalidade é a variação previsível de demanda em certas épocas. Em e-commerce brasileiro, as datas comerciais e as campanhas dos marketplaces mudam a demanda de forma forte e repetida.

**Fórmulas:**

`Índice sazonal do mês = Vendas do mês no ano anterior ÷ Média mensal de vendas do ano anterior`

`Previsão do mês = Média mensal base atual × Índice sazonal × (1 + Crescimento esperado)`

`Data limite do pedido = Data do evento − Dias de antecedência do estoque − Tempo de envio ao Full/depósito − Lead time do fornecedor`

**Exemplo numérico (Black Friday):**

- Novembro do ano anterior: 1.800 unidades; média mensal do ano anterior: 1.000 → índice sazonal = **1,8**
- Média mensal atual: 1.100 unidades; crescimento esperado: 10%
- Previsão para novembro = 1.100 × 1,8 × 1,10 = **2.178 unidades**
- Black Friday 2026: 27/11. Estoque precisa estar disponível 10 dias antes (período de aquecimento), o envio ao Full leva 7 dias e o lead time do fornecedor é 20 dias.
- Data limite do pedido = 27/11 − 10 − 7 − 20 = **21/10**

**Calendário comercial do e-commerce brasileiro:**

| Data | Quando | Observação |
|---|---|---|
| Volta às aulas | Janeiro a fevereiro | Papelaria, mochilas, eletrônicos |
| Dia do Consumidor | 15 de março | Campanhas de desconto |
| Páscoa | Março ou abril (data móvel) | Chocolates, presentes |
| Dia das Mães | 2º domingo de maio | 2ª maior data do varejo |
| Dia dos Namorados | 12 de junho | Presentes |
| Dia dos Pais | 2º domingo de agosto | Presentes masculinos |
| Campanhas "dia duplo" | 9/9, 10/10, 11/11, 12/12 | Fortes na Shopee, com picos de 1 dia |
| Dia das Crianças | 12 de outubro | Brinquedos |
| Black Friday | Última sexta de novembro | Maior pico do ano; o mês inteiro aquece |
| Natal | Dezembro (pico até ~15/12 por causa do frete) | Vendas caem após o prazo de entrega |

**Regras de ajuste:**

- Após o pico, a demanda costuma cair abaixo da média por 1 a 3 semanas. Não usar o mês do pico como base para a compra seguinte.
- Fornecedores e transportadoras atrasam mais em outubro, novembro e dezembro. Somar alguns dias de folga ao lead time.
- Devoluções aumentam depois de datas de presente, o que devolve unidades ao estoque (ver seção de devoluções).
- Sem histórico do ano anterior, usar o índice sazonal da categoria ou de SKUs semelhantes e marcar a previsão como de baixa confiança.

---

## Mercado Livre: taxas de venda, repasse, ruptura e devolução

> Valores de referência pesquisados em setembro de 2026. As tarifas mudam com frequência: confirmar sempre na Central de Vendedores antes de usar em precificação.

**Tarifas de venda:**

| Item | Referência |
|---|---|
| Comissão no anúncio Clássico | 10% a 14% do preço, conforme a categoria |
| Comissão no anúncio Premium | 15% a 19% do preço, conforme a categoria (maior exposição e parcelamento sem juros) |
| Tarifa por unidade | Desde março de 2026, produtos a partir de R$ 19 pagam tarifa variável por faixa de peso e de preço, no lugar do antigo custo fixo |
| Frete | Com frete grátis, o vendedor paga parte do frete; vendedores com boa reputação têm desconto |

**Prazo de repasse (liberação do dinheiro), com Mercado Envios:**

| Situação do vendedor | Produto novo | Produto usado |
|---|---|---|
| Vendedor com histórico | 8 dias após a entrega | 12 dias |
| Vendedor novo | 12 dias | 12 dias |

Fora do Mercado Envios o prazo pode chegar a 28 dias, ou menos se o comprador confirmar o recebimento.

**Exemplo de impacto no caixa:** venda de R$ 120 em 01/10, entregue em 04/10 → dinheiro disponível por volta de 12/10. O PMR desse canal fica em torno de 11 dias após a venda.

**Ruptura de estoque anunciado:**

- Venda cancelada por falta de estoque conta como cancelamento do vendedor e prejudica a reputação (termômetro).
- Anúncio sem estoque sai das buscas e perde relevância; ao voltar, o ranqueamento costuma demorar a se recuperar.
- No Full, ruptura significa perder o selo Full e a entrega rápida até a reposição chegar ao centro de distribuição.
- **Consequência para compras:** SKUs no Full precisam de lead time estendido (lead time do fornecedor + tempo de agendamento e recebimento no Full).

**Devolução:**

- O Código de Defesa do Consumidor garante 7 dias de arrependimento em compras online (art. 49).
- O programa Compra Garantida do Mercado Livre amplia a devolução para a maioria dos produtos (referência: até 30 dias; confirmar por categoria).
- Unidades devolvidas em condição de venda voltam ao estoque; as avariadas viram perda.

---

## Shopee: taxas de venda, repasse, ruptura e devolução

> Valores de referência pesquisados em setembro de 2026 (tabela vigente em 2026). Confirmar sempre na Central do Vendedor Shopee antes de usar em precificação.

**Comissão para vendedor CNPJ, por faixa de preço do item:**

| Preço do item | Comissão | Tarifa fixa por item |
|---|---|---|
| Até R$ 79,99 | 20% | R$ 4 |
| R$ 80 a R$ 99,99 | 14% | R$ 16 |
| R$ 100 a R$ 199,99 | 14% | R$ 20 |
| R$ 200 a R$ 499,99 | 14% | R$ 26 |
| Acima de R$ 500 | 14% | R$ 26 |

- **Vendedor CPF:** mais R$ 3 por item vendido.
- **Campanhas de destaque:** mais 2,5% sobre as vendas quando a loja participa.
- **Programa de Frete Grátis:** participação obrigatória desde março de 2026.
- Não há teto de comissão por item.

**Exemplo numérico:** item de R$ 59,90 (CNPJ) → comissão 20% = R$ 11,98 + tarifa fixa R$ 4 = **R$ 15,98 de taxa (26,7% do preço)**. A tarifa fixa pesa muito em itens baratos.

**Prazo de repasse:** o pagamento fica retido até o pedido ser concluído, ou seja, quando o comprador confirma o recebimento ou quando termina o prazo de confirmação automática após a entrega. Em seguida o valor vai para a carteira do vendedor. Confirmar o prazo exato na central do vendedor.

**Ruptura de estoque anunciado:**

- Pedido cancelado pelo vendedor por falta de estoque aumenta a taxa de não cumprimento de pedidos e pode gerar pontos de penalidade.
- Acúmulo de pontos pode restringir a loja: perda de participação em campanhas, menor exposição e suspensão temporária de anúncios.
- **Consequência para compras:** nas campanhas 9/9, 10/10, 11/11 e 12/12 a demanda de um único dia pode passar de uma semana normal. Faltar estoque nesses dias gera cancelamentos em massa.

**Devolução:**

- O CDC garante 7 dias de arrependimento; a Garantia Shopee define o prazo para o comprador pedir devolução ou reembolso após a entrega.
- Pedidos cancelados ou reembolsados não pagam comissão.

---

## Impacto de devoluções e repasse dos marketplaces na reposição de estoque

Devoluções e prazos de repasse afetam quanto comprar (demanda líquida) e quando há dinheiro para comprar (caixa).

**Fórmulas:**

`Unidades que retornam ao estoque = Vendas brutas × Taxa de devolução × % devolvido em condição de venda`

`Demanda líquida para reposição = Vendas brutas − Unidades que retornam ao estoque`

**Exemplo numérico:**

- Vendas brutas do mês: 1.000 unidades
- Taxa de devolução: 5% → 50 unidades devolvidas
- 60% chegam em condição de venda → 30 unidades voltam ao estoque
- Demanda líquida para reposição = 1.000 − 30 = **970 unidades**
- As 20 unidades avariadas são perda e entram no custo do SKU

**Impacto do repasse no caixa de compras:**

`Caixa travado em repasse = Faturamento médio diário × Prazo médio de repasse (dias)`

- Faturamento médio diário: R$ 4.000; prazo médio de repasse: 12 dias
- Caixa travado = 4.000 × 12 = **R$ 48.000** que já foram vendidos mas ainda não podem pagar fornecedores

**Regras práticas:**

- SKUs com taxa de devolução alta (acima de 8%) precisam de conferência antes de voltar ao estoque disponível; não contar como disponível até a conferência.
- Planejar compras grandes (Black Friday) considerando que o dinheiro das vendas de outubro só entra depois do repasse.

---

## Nossas regras específicas

- [ ] Quais são os principais fornecedores, e qual o MOQ (em unidades ou R$) e o múltiplo de caixa de cada um?
- [ ] Quais as condições de pagamento atuais com cada fornecedor (à vista, 30/60/90 dias, desconto para PIX)?
- [ ] Qual o custo de capital mensal que a empresa usa para decidir entre desconto à vista e prazo?
- [ ] Quais SKUs classe A dependem de um único fornecedor? Existe fornecedor alternativo mapeado?
- [ ] Qual o desconto mínimo por volume que justifica comprar mais de 60 dias de cobertura?
- [ ] Com quantos dias de antecedência a empresa quer o estoque pronto para Black Friday e para as campanhas da Shopee? A loja participa dessas campanhas?
- [ ] No Mercado Livre, quais SKUs estão no Full, qual tipo de anúncio usa (Clássico ou Premium) e quanto tempo leva o envio ao centro de distribuição?
- [ ] Qual a taxa de devolução média por canal, e que percentual das devoluções volta em condição de venda?
