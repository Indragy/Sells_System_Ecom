# Gerente financeiro: margens por patente, unit economics e oferta

Data: 14/12/2026. Responde às 6 perguntas de `PROMPT.md`. As perguntas 1 e 6 têm mais profundidade.
Nenhum código do produto foi alterado. Nenhum dado real de loja foi usado. Nada foi commitado.

## Como ler

- **DADO**: número publicado, com link e data de consulta.
- **HIPÓTESE**: premissa minha, que precisa ser validada.
- **Pesquisa**: as buscas foram feitas em 14/12/2026 com a ferramenta de busca. A leitura direta das páginas foi bloqueada pela rede desta sessão: `www.planalto.gov.br`, `www.contabilizei.com.br` e `stripe.com` não resolvem. Por isso, os números de tarifa vêm dos trechos das páginas que a busca retornou, quase sempre de sites de terceiros. Cada um está marcado com "via busca". Confira no painel oficial antes de precificar (veja a seção 8).
- **graphify**: o `CLAUDE.md` pede `graphify query` antes de ler código, mas o comando não está instalado nesta sessão (`graphify: command not found`). Li só dois trechos de `src/analysis.py`, citados na seção 7.
- **Faturamento**: as patentes usam faturamento **mensal**. O Simples usa a receita bruta dos últimos 12 meses (RBT12). Converti com RBT12 = faturamento mensal × 12.

---

## 1. Margens de lucro por patente (pergunta 1, em profundidade)

### 1.1 Resultado (ponto médio de cada faixa)

| Patente | Faturamento/mês (ponto usado) | Regime e imposto sobre a venda | Margem bruta | Margem de contribuição | Margem líquida | Margem líquida no piso e no teto da faixa |
|---|---|---|---|---|---|---|
| Soldado | R$ 2–5 mil (R$ 3,5 mil) | Simples 4,00% (ou MEI) | 51,0% | 19,7% | **11,1%** | 4,7% / 13,7% |
| Cabo | R$ 10–20 mil (R$ 15 mil) | Simples 4,00% | 51,0% | 20,7% | **12,7%** | 8,7% / 13,9% |
| 3º Sargento | R$ 30–60 mil (R$ 45 mil) | Simples 6,93% | 48,1% | 16,7% | **6,7%** | 8,0% / 6,1% |
| 2º Sargento | R$ 70–100 mil (R$ 85 mil) | Simples 8,49% | 46,5% | 15,9% | **5,9%** | 6,3% / 5,5% |
| 1º Sargento | R$ 100–200 mil (R$ 150 mil) | Simples 9,45% | 45,5% | 14,5% | **4,5%** | 5,1% / 3,3% |
| Tenente | R$ 500 mil–1 mi+ (R$ 750 mil) | **Fora do Simples**: Lucro Presumido, 13,65% + IRPJ/CSLL 2,81% | 46,3% | 13,6% | **2,8%** | 2,9% / 2,7% |
| Capitão | R$ 1–5 mi (R$ 3 mi) | Lucro Presumido, 13,65% + IRPJ/CSLL 3,01% | 48,3% | 17,1% | **7,1%** | 7,2% / 7,0% |
| Coronel | R$ 5–15 mi (R$ 10 mi) | Lucro Real (acima de R$ 78 mi/ano), 15,92% + IRPJ/CSLL | 48,1% | 17,5% | **7,6%** | 10,7% (Presumido) / 7,6% |

Origem: **HIPÓTESE calculada com DADOS**. As tarifas e o Simples são DADOS; o mix de canais, o ticket, o CMV, a mídia, a devolução e o custo fixo são HIPÓTESES (seção 1.3). O CSV está em `margens_por_patente.csv`, e a conta pode ser refeita com o script descrito na seção 1.6.

**O que a tabela mostra:**

1. **A margem líquida cai do Cabo até o Tenente.** O Simples sobe de 4% para cerca de 10,7%. No Tenente, sair do Simples custa mais de 3 pontos de imposto (de cerca de 10,7% para 13,65% + 2,81%).
2. **O CMV decide tudo, mais que o canal.** Com CMV de 50% para todos, a margem líquida fica negativa do 1º Sargento até o Coronel: −0,5%, −7,2%, −4,9% e −1,2% (seção 1.5). Os Oficiais só fecham a conta se comprarem melhor (CMV de 36% a 40%, HIPÓTESE): com importação, fábrica ou marca própria.
3. **Os canais levam de 20% a 25% da receita** (comissão, tarifa fixa e frete do vendedor), mais 3% de devolução e de 3% a 8% de mídia. Num marketplace, a margem de contribuição de 15% a 20% é estreita. É aí que o Alfred gera valor: estoque parado e ruptura comem justamente essa margem.

### 1.2 Imposto: Simples Nacional, Anexo I (comércio)

**DADO.** LC 123/2006, Anexo I, na redação da LC 155/2016, vigente desde 2018. Tabela confirmada por várias fontes via busca em 14/12/2026: [Agilize, Anexo I 2026](https://agilize.com.br/artigos/?p=510), [Contabilizei](https://www.contabilizei.com.br/contabilidade-online/anexo-1-simples-nacional/), [buscadorncm](https://buscadorncm.com.br/simples-nacional/anexo-i), [Senado, LC 123 Anexo](https://legis.senado.leg.br/norma/40180341/publicacao/40181079). A página do Planalto não abriu nesta sessão.

| Faixa | RBT12 | Alíquota nominal | Parcela a deduzir |
|---|---|---|---|
| 1ª | até R$ 180.000 | 4,00% | 0 |
| 2ª | R$ 180.000,01 a 360.000 | 7,30% | R$ 5.940 |
| 3ª | R$ 360.000,01 a 720.000 | 9,50% | R$ 13.860 |
| 4ª | R$ 720.000,01 a 1.800.000 | 10,70% | R$ 22.500 |
| 5ª | R$ 1.800.000,01 a 3.600.000 | 14,30% | R$ 87.300 |
| 6ª | R$ 3.600.000,01 a 4.800.000 | 19,00% | R$ 378.000 |

**Fórmula da alíquota efetiva (DADO):** (RBT12 × nominal − parcela a deduzir) ÷ RBT12.

| Faturamento mensal | RBT12 | Alíquota efetiva | Conta |
|---|---|---|---|
| R$ 2 mil a R$ 15 mil | R$ 24 mil a R$ 180 mil | 4,00% | 1ª faixa |
| R$ 20 mil | R$ 240 mil | 4,83% | (240.000 × 7,3% − 5.940) ÷ 240.000 |
| R$ 30 mil | R$ 360 mil | 5,65% | (26.280 − 5.940) ÷ 360.000 |
| R$ 45 mil | R$ 540 mil | 6,93% | (51.300 − 13.860) ÷ 540.000 |
| R$ 60 mil | R$ 720 mil | 7,58% | (68.400 − 13.860) ÷ 720.000 |
| R$ 70 mil | R$ 840 mil | 8,02% | (89.880 − 22.500) ÷ 840.000 |
| R$ 85 mil | R$ 1,02 mi | 8,49% | (109.140 − 22.500) ÷ 1.020.000 |
| R$ 100 mil | R$ 1,2 mi | 8,83% | (128.400 − 22.500) ÷ 1.200.000 |
| R$ 150 mil | R$ 1,8 mi | 9,45% | (192.600 − 22.500) ÷ 1.800.000 |
| R$ 200 mil | R$ 2,4 mi | 10,66% | (343.200 − 87.300) ÷ 2.400.000 |
| R$ 300 mil | R$ 3,6 mi | 11,88% | 5ª faixa, no teto. **Sublimite de ICMS**: acima disso, o ICMS sai do DAS e é pago à parte. |
| R$ 400 mil | R$ 4,8 mi | 11,13% sem o ICMS + ICMS por fora | 6ª faixa. **Teto do Simples.** |

Pontos de atenção (consulte um **contador**):

- **Teto de R$ 4,8 milhões por ano**, ou R$ 400 mil por mês na média. O Tenente começa em R$ 500 mil por mês (R$ 6 milhões por ano), então **nenhum Oficial cabe no Simples**. A troca de regime acontece dentro da lacuna de R$ 200 mil a R$ 500 mil (seção 1.7).
- **2027 e 2028**: a página do Senado mostra a 6ª faixa com 18,90% e partilha com CBS e IBS ([Senado, Anexo XVIII](https://legis.senado.leg.br/norma/40180341/publicacao/40181079), via busca em 14/12/2026). O optante do Simples pode escolher recolher IBS e CBS fora do DAS ([Agência Gov, 09/2026](https://agenciagov.ebc.com.br/noticias/202609/empresas-do-simples-nacional-ja-podem-optar-pelo-recolhimento-de-ibs-e-cbs-fora-do-regime-unificado); [manual da Receita](https://www8.receita.fazenda.gov.br/SimplesNacional/Arquivos/manual/Manual%20op%C3%A7%C3%A3o%20regime%20regular%20IBS%20e%20CBS%20no%20Simples%20Nacional.pdf)). Isso só vale a pena para quem vende a empresas. **Não verifiquei** as alíquotas finais de 2027: as contas usam a tabela vigente em 2026.
- **ICMS-ST, antecipação e DIFAL na compra de outro estado** podem somar de 0% a 3% ao custo do Simples, conforme o estado e o NCM. Não entram na conta. **Contador obrigatório.**
- **Soldado**: com até R$ 81 mil por ano (cerca de R$ 6,75 mil por mês), ele pode ser **MEI**, com DAS fixo mensal em vez de 4%. O teto do MEI e o valor do DAS são conhecimento meu e **não foram verificados nesta sessão**. Confira em gov.br/mei.

**Fora do Simples (Tenente, Capitão e Coronel):**

| Item | Valor | Origem |
|---|---|---|
| Lucro Presumido, comércio: presunção de 8% para o IRPJ e de 12% para a CSLL | IRPJ 15% × 8% = 1,20%; CSLL 9% × 12% = 1,08% | DADO via busca: [USP, aula de Lucro Presumido](https://edisciplinas.usp.br/pluginfile.php/5826025/mod_resource/content/1/Aula%20%20-%20Regimes%20de%20Tributa%C3%A7%C3%A3o%20-%20Lucro%20Presumido.pdf); [Contábeis, fórum](https://www.contabeis.com.br/forum/tributos-federais/224398/impostos-empresa-lucro-presumido-comercio-e-servicos/), em 14/12/2026 |
| Adicional de IRPJ: 10% sobre o lucro presumido acima de R$ 20 mil por mês | Tenente: (8% × 750 mil − 20 mil) × 10% ÷ 750 mil = 0,53% | Regra conhecida; **não verificada** nesta sessão |
| PIS e Cofins cumulativos | 0,65% + 3,00% = 3,65% | DADO via busca, mesmas fontes |
| ICMS líquido (débito − crédito; venda interestadual a consumidor final com DIFAL) | **10% da receita** | **HIPÓTESE**. A conta: cerca de 18% de débito − crédito de cerca de 15% × CMV, mais ST. Varia por estado e NCM. **Contador obrigatório.** |
| Lucro Real obrigatório acima de R$ 78 milhões por ano (R$ 6,5 milhões por mês) | Coronel acima de R$ 6,5 milhões por mês | Lei 9.718/1998, art. 13. Conhecimento meu, **não verificado** nesta sessão |
| Lucro Real: PIS e Cofins não cumulativos | 9,25% × (1 − CMV) = 5,92% com CMV de 36% | Alíquota DADO conhecido. O crédito só sobre o CMV é HIPÓTESE |
| Lucro Real: IRPJ e CSLL | 34% do lucro antes do IR | Regra conhecida |

### 1.3 Tarifas de canal (DADO) e premissas de uso (HIPÓTESE)

Todas as tarifas foram consultadas em 14/12/2026, via busca. As fontes oficiais (Central do Vendedor) não abriram nesta sessão.

| Canal | Tarifa usada | Fonte e nota |
|---|---|---|
| **Mercado Livre**, anúncio Clássico | 13% de comissão (DADO: faixa de 10% a 14% por categoria; Premium de 15% a 19%) | [Bling](https://blog.bling.com.br/taxas-mercado-livre/), [Tray](https://tray.com.br/escola/comissao-do-mercado-livre/), [Ruacep 2026](https://www.ruacep.com.br/guias/ecommerce/comissao-marketplace-ml-amazon-shopee-magalu-2026/). O valor exato de 13% é HIPÓTESE dentro dessa faixa. |
| Mercado Livre, frete do vendedor | Até 0,3 kg: R$ 6,85 (de R$ 19 a R$ 48,99) e R$ 7,75 (de R$ 49 a R$ 78,99), DADO. Acima de R$ 79, frete grátis pago pelo vendedor: **R$ 20 por pedido, HIPÓTESE** (a tabela cita R$ 12,35 para 0,3 kg). | [Ecommerce na Prática, frete ML](https://ecommercenapratica.com/blog/como-calcular-frete-no-mercado-livre/), [GoSmarter, tabela 2026](https://gosmarter.com.br/tabela-frete-mercado-livre-2026/). Desde março de 2026, o "custo fixo" virou tarifa por peso e faixa de preço; as fontes divergem. |
| **Shopee**, CNPJ (tabela de 01/10/2026) | Até R$ 79,99: 20% + R$ 4,50. De R$ 80 a R$ 99,99: 14% + R$ 16. De R$ 100 a R$ 199,99: 14% + R$ 20. A partir de R$ 200: 14% + R$ 26. | [Central do Varejo](https://centraldovarejo.com.br/como-vender-na-shopee-em-2026-e-quanto-custa-por-venda/), [Ecommerce na Prática](https://ecommercenapratica.com/blog/taxa-shopee/), [YAV](https://yav.com.br/blog/shopee-comissao-fixa-faixa-de-preco/). Há divergência: a GoSmarter fala em fim do teto e taxa de até R$ 7. |
| **Amazon** | 13% de comissão (DADO: 10% a 15% por categoria; plano Profissional de R$ 19 por mês, grátis por 12 meses) + **10% de frete DBA/FBA, HIPÓTESE** | [Ecommerce na Prática, comissão Amazon](https://ecommercenapratica.com/blog/comissao-amazon/), [YAV](https://yav.com.br/blog/quanto-custa-vender-amazon-2026/) |
| **Magalu** | 16% (DADO: 10% a 20% por categoria; 9,9% promocional para novos vendedores) + R$ 5 por item (DADO: R$ 3 a R$ 5) + **8% de frete, HIPÓTESE** | [Mercado e Consumo, 25/02/2026](https://mercadoeconsumo.com.br/25/02/2026/ecommerce/magalu-reduz-taxa-pela-metade-para-atrair-novos-vendedores/), [TOTVS](https://www.totvs.com/blog/cat-digital-commerce/marketplace-magalu/), [Base](https://base.com/pt-BR/blog/como-vender-na-magalu-marketplace/) |
| **Gateway Mercado Pago** (loja própria) | Crédito: 4,98% na hora, 4,48% ou 4,49% em 14 dias, 3,99% em 30 dias. Pix: 0,99%. Boleto: 3,99%. | [Mercado Pago, link de pagamento](https://www.mercadopago.com.br/ferramentas-para-vender/link-de-pagamento?code=KGMU3), [Mercado Pago, redes sociais](https://www.mercadopago.com.br/como-receber-pagamentos/redes-sociais), páginas oficiais via busca |
| **Pagar.me** | Básico: 3,99% + R$ 0,40. Intermediário: 3,49% + R$ 0,40. Avançado: 2,39% + R$ 0,40. Boleto de R$ 2,49 a R$ 3,49. **Sem data**; o site diz "sob consulta". | [Shopify BR, terceiros](https://www.shopify.com/br/blog/taxas-de-processamento-de-cartoes-de-credito), [nfe.io](https://nfe.io/blog/pagamentos/pagar-me-taxas). **Não verificado.** |
| **Stripe Brasil** | 3,99% + R$ 0,39 por cartão nacional | Terceiros ([AbacatePay](https://www.abacatepay.com/blog/taxas-da-stripe), já em `03_premissas.csv`). A página oficial [stripe.com/br/pricing](https://stripe.com/br/payments/pricing) apareceu na busca sem os números, e o host está bloqueado nesta sessão. **Não verificado.** |

Custo de canal por R$ 1 de venda, calculado com as tarifas acima:

| Ticket | Mercado Livre | Shopee | Amazon | Magalu | Loja própria |
|---|---|---|---|---|---|
| R$ 60 | 25,9% | 27,5% | 23,0% | 32,3% | 12,1% |
| R$ 75 | 23,3% | 26,0% | 23,0% | 30,7% | 12,1% |
| R$ 150 | 26,3% | 27,3% | 23,0% | 27,3% | 12,1% |

Conta da loja própria: gateway de 0,6 × 4,49% + 0,4 × 0,99% = 3,09%, mais 1% de plataforma (HIPÓTESE) e 8% de frete subsidiado (HIPÓTESE).
Exemplo do Mercado Livre a R$ 75: 13% + 7,75 ÷ 75 = 23,3%.
Exemplo da Shopee a R$ 75: 20% + 4,50 ÷ 75 = 26,0%. Na Shopee, um produto a R$ 85 paga 14% + 16 ÷ 85 = 32,8%. **O degrau de R$ 79,99 para R$ 80 encarece a venda em quase 7 pontos.** O Alfred deve avisar isso ao lojista.

**Premissas por patente (todas HIPÓTESE):**

| Patente | Mix de canais (ML / Shopee / Amazon / Magalu / loja própria) | Ticket | CMV | Mídia paga | Devolução | Custo fixo |
|---|---|---|---|---|---|---|
| Soldado | 40 / 50 / 0 / 0 / 10 | R$ 60 | 45% | 3% | 3% | R$ 300 por mês (8,6%) |
| Cabo | 45 / 40 / 5 / 0 / 10 | R$ 75 | 45% | 4% | 3% | R$ 1.200 por mês (8%) |
| 3º Sargento | 45 / 30 / 10 / 5 / 10 | R$ 75 | 45% | 5% | 3% | 10% |
| 2º Sargento | 45 / 25 / 10 / 5 / 15 | R$ 75 | 45% | 5% | 3% | 10% |
| 1º Sargento | 40 / 25 / 10 / 5 / 20 | R$ 75 | 45% | 6% | 3% | 10% |
| Tenente | 35 / 15 / 15 / 5 / 30 | R$ 150 | 40% | 8% | 3% | 8% |
| Capitão | 30 / 10 / 15 / 5 / 40 | R$ 150 | 38% | 8% | 3% | 7% |
| Coronel | 25 / 10 / 15 / 5 / 45 | R$ 150 | 36% | 8% | 3% | 6% |

Base das hipóteses:

- **Devolução de 3%**: 10% dos pedidos voltam × cerca de 30% de perda por pedido devolvido (frete de ida e volta e avaria). Os 10% vêm do Nuvem Envios, citado pela [Consumidor Moderno, 2021](https://consumidormoderno.com.br/devolucao-produtos-cx-jornada/). O frete reverso custa de 1,5 a 2 vezes o frete de ida, segundo a ABComm via [Ruacep](https://www.ruacep.com.br/guias/ecommerce/logistica-reversa-ecommerce/). Na moda, a devolução chega a 20% a 40%; para essa categoria, use 6% a 8%.
- **Mídia paga**: o ROAS típico do e-commerce é de 2 a 4 ([Bling, 13/02/2026](https://blog.bling.com.br/o-que-e-roas-como-calcular/)). Não achei dado publicado de mídia como % do faturamento nem de ACOS de Mercado Ads ou Shopee Ads (**não verificado**).
- **CMV**: não há benchmark brasileiro publicado. A TrueProfit dá de 55% a 65% de margem bruta para lojas próprias no exterior, ou seja, CMV de 35% a 45% ([TrueProfit, 2026](https://trueprofit.io/pt-br/blog/what-is-a-good-gross-profit-margin)). Para eletrônicos, a margem fica entre 10% e 30% ([Empreender](https://empreender.com.br/margem-lucro-ideal-produtos-ecommerce/)). O Sebrae só publica o método, sem benchmark ([Sebrae PR](https://sebraepr.com.br/comunidade/artigo/como-calcular-minha-margem-de-lucro)).
- **Pró-labore**: a margem líquida do Soldado e do Cabo **não desconta pró-labore**, porque o dono trabalha sem salário. Isso infla essas duas margens.

### 1.4 A conta completa de um exemplo: 2º Sargento, R$ 85 mil por mês

| Linha | % da receita | R$ por mês | Conta |
|---|---|---|---|
| Receita bruta | 100,0% | 85.000 | |
| (−) Simples, Anexo I | 8,49% | 7.220 | RBT12 de R$ 1,02 milhão, 4ª faixa |
| (−) CMV | 45,0% | 38.250 | HIPÓTESE |
| **= Margem bruta** | **46,5%** | 39.530 | |
| (−) Canais | 22,65% | 19.253 | 0,45 × 23,3% + 0,25 × 26,0% + 0,10 × 23,0% + 0,05 × 30,7% + 0,15 × 12,1% |
| (−) Devolução | 3,0% | 2.550 | HIPÓTESE |
| (−) Mídia paga | 5,0% | 4.250 | HIPÓTESE |
| **= Margem de contribuição** | **15,9%** | 13.477 | |
| (−) Custo fixo | 10,0% | 8.500 | 2 pessoas, aluguel, contador e sistemas; HIPÓTESE |
| **= Margem líquida** | **5,9%** | 4.977 | O IR já está no DAS |

### 1.5 Sensibilidade ao CMV (margem líquida no ponto médio)

| Patente | CMV 35% | CMV da tabela | CMV 50% | CMV 55% |
|---|---|---|---|---|
| Soldado | 21,1% | 11,1% | 6,1% | 1,1% |
| Cabo | 22,7% | 12,7% | 7,7% | 2,7% |
| 3º Sargento | 16,7% | 6,7% | 1,7% | −3,3% |
| 2º Sargento | 15,9% | 5,9% | 0,9% | −4,1% |
| 1º Sargento | 14,5% | 4,5% | −0,5% | −5,5% |
| Tenente | 7,8% | 2,8% | −7,2% | −12,2% |
| Capitão | 10,1% | 7,1% | −4,9% | −9,9% |
| Coronel | 8,2% | 7,6% | −1,2% | −5,7% |

Cada 5 pontos de CMV mudam a margem líquida em 5 pontos. Para um lojista de marketplace, comprar melhor vale mais que trocar de canal. Isso dá ao Alfred um argumento de venda: "custo total do fornecedor", que está na lente de compras.

### 1.6 Como refazer a conta

O script de cálculo ficou fora do repositório (`/tmp/claude-0/s/630762311606/scratchpad/margens.py`, que é temporário). As fórmulas estão todas nesta seção. Para guardar o script, mova-o para `avaliacao_comercial/` ao lado de `unit_economics.py`. Não fiz isso para não criar arquivo além dos dois pedidos.

### 1.7 Lacunas da régua (sem mudar a régua)

| Lacuna | Anual | O que acontece | Proposta de tratamento |
|---|---|---|---|
| R$ 5 mil a R$ 10 mil | R$ 60 mil a R$ 120 mil | Passa do limite do MEI (cerca de R$ 81 mil, **não verificado**) | Tratar como "Soldado em promoção": mesmo plano do Soldado, com alerta de saída do MEI |
| R$ 20 mil a R$ 30 mil | R$ 240 mil a R$ 360 mil | 2ª faixa do Simples (4,8% a 5,7%) | Mesmo plano do Cabo; o Alfred avisa a mudança de faixa |
| R$ 60 mil a R$ 70 mil | R$ 720 mil a R$ 840 mil | Entra na 4ª faixa | Mesmo plano do 3º Sargento |
| **R$ 200 mil a R$ 500 mil** | **R$ 2,4 milhões a R$ 6 milhões** | **É a lacuna crítica.** Passa do sublimite do ICMS (R$ 300 mil por mês) e do teto do Simples (R$ 400 mil por mês). É aí que o lojista mais precisa de contador e planejamento tributário. | Sugiro ao fundador criar uma patente de transição, por exemplo "Subtenente", em vez de esticar o 1º Sargento ou o Tenente. **A decisão é do fundador.** É também a faixa do cliente ideal do Pro em `docs/OFERTAS.md` (R$ 200 mil a R$ 2 milhões). |

Regra provisória: até o fundador decidir, quem cai numa lacuna fica com a patente **de baixo**. Isso é conservador para o preço e não promete o que o plano de cima entrega.

---

## 2. Pesquisa de mercado (pergunta 2, resumo; o CEO aprofunda)

- **Tamanho do mercado.** As fontes divergem. A ABComm projeta cerca de R$ 259 bilhões em 2026 ([GoSmarter, citando a ABComm](https://gosmarter.com.br/?p=14378)). A Confi/Neotrust projeta R$ 462,5 bilhões em 2026 e mostra pedidos +34,8% e tíquete −13,3% no 1º semestre de 2026 ([mesma fonte](https://gosmarter.com.br/?p=14466); [Meio & Mensagem](https://www.meioemensagem.com.br/marketing/e-commerce-brasileiro-fatura-r-2084-bilhoes-no-1o-semestre)). A diferença é de metodologia. **Não verificado** qual inclui marketplace e viagens.
- **Lojas por faixa de faturamento**: não encontrei dado público. **Não verificado.** O caminho é o NuvemCommerce 2026 ([PDF](https://site.nuvemshop.com.br/hubfs/%5BBR%5D%20Descarreg%C3%A1veis/NuvemCommerce%202026.pdf)) ou a Receita (optantes do Simples por faixa).
- **Gasto com ferramentas por patente**: HIPÓTESE, sem fonte, entre 1% e 3% do faturamento nas Praças (ERP, integrador, emissor de nota). Validar nas conversas de venda.

## 3. Plano para atualizar o Alfred (pergunta 3, visão financeira)

Pela ótica de caixa, a ordem é:

1. **G4, custo de IA, com teto global.** É o único bloqueante que pode gerar prejuízo ilimitado.
2. **G3, Stripe real em modo teste**, e confirmar a taxa oficial.
3. **G9, previsão.** Sem previsão melhor que a média móvel, o valor da seção 6 não existe.
4. **G11, lojas reais.**

G1, G2 e G8 correm em paralelo; os prazos ficam com o CTO. O critério de pronto financeiro do G4: 3 a 5 chamadas reais medidas com `count_tokens`; o custo por mensagem confirmado em até ±20% de US$ 0,069; e um teste que prova que o teto global corta o gasto.

## 4 e 5. Servidor e banco (perguntas 4 e 5)

Ficam com o CTO. Para o financeiro, a regra é que a infraestrutura não passe de 5% do MRR em nenhum degrau. Hoje `visual/dados/escala.csv` estima de 2,8% a 4,6%, como HIPÓTESE.

---

## 6. Oferta por patente (pergunta 6, em profundidade)

### 6.1 Valor que o Alfred gera por mês (todas as premissas são HIPÓTESE)

As premissas e a fórmula:

- Estoque médio = 60 dias de CMV = 2 × CMV% × faturamento.
- Excesso = 25% do estoque. O Alfred libera 40% desse excesso.
- O capital liberado custa 2% ao mês (oportunidade, armazenagem e obsolescência).
- Ruptura: 4% da venda é perdida por falta de estoque. O Alfred recupera 1/4 disso, que vale a margem de contribuição da patente.
  - Referência: a ruptura em supermercados fica entre 10,8% e 13,9% dos itens ([Diário do Comércio, 07/2026](https://diariodocomercio.com.br/negocios/ruptura-supermercados-menor-nivel/); [Mundo do Marketing](https://mundodomarketing.com.br/cafe-ovose-cesta-basica-como-a-ruptura-esta-redesenhando-o-varejo)). É % de itens, não de vendas, e é outro setor. Por isso os 4% seguem HIPÓTESE.
- Horas poupadas: de 4 a 400 horas por mês, a R$ 40 por hora nas Praças e R$ 60 por hora nos Oficiais.

| Patente | Estoque (R$) | Capital liberado uma vez (R$) | Custo do capital por mês | Ruptura evitada por mês | Horas por mês | **Valor por mês** | 10% a 20% do valor |
|---|---|---|---|---|---|---|---|
| Soldado | 3.150 | 315 | 6 | 7 | 160 (4 h) | **173** | R$ 17–35 |
| Cabo | 13.500 | 1.350 | 27 | 31 | 320 (8 h) | **378** | R$ 38–76 |
| 3º Sargento | 40.500 | 4.050 | 81 | 75 | 640 (16 h) | **796** | R$ 80–159 |
| 2º Sargento | 76.500 | 7.650 | 153 | 135 | 960 (24 h) | **1.248** | R$ 125–250 |
| 1º Sargento | 135.000 | 13.500 | 270 | 217 | 1.600 (40 h) | **2.088** | R$ 209–418 |
| Tenente | 600.000 | 60.000 | 1.200 | 1.020 | 7.200 (120 h) | **9.420** | R$ 942–1.884 |
| Capitão | 2.280.000 | 228.000 | 4.560 | 5.130 | 14.400 (240 h) | **24.090** | R$ 2.409–4.818 |
| Coronel | 7.200.000 | 720.000 | 14.400 | 17.500 | 24.000 (400 h) | **55.900** | R$ 5.590–11.180 |

Duas observações:

- **Nas Praças, 80% do valor são horas poupadas**, não estoque. A promessa forte para elas é tempo e "não faltar o campeão de vendas".
- **O capital liberado é caixa de uma vez só.** Para o 1º Sargento são R$ 13,5 mil, mais de 30 meses de assinatura do Pro. É a melhor âncora de venda, mas depende de G9 e G11 para ser provada.

### 6.2 Unit economics do Alfred por plano, com o imposto do próprio Alfred

**Achado:** `unit_economics.py` e `03_unit_economics.csv` **não descontam o imposto sobre a receita do Alfred**.

- Um SaaS no Simples cai no **Anexo V (15,5% na 1ª faixa)** se o Fator R (folha ÷ receita) ficar abaixo de 28%. Fica no **Anexo III (6%)** se o Fator R for de 28% ou mais. DADO via busca em 14/12/2026: [Agilize, software no Simples](https://agilize.com.br/artigos/simples-nacional-para-software); [Jornal Contábil, Fator R](https://jornalcontabil.com.br/noticia/simples-nacional-veja-como-funciona-o-fator-r-para-startups/).
- Com o fundador sem pró-labore (`pro_labore_brl = 0` em `03_premissas.csv`), o Fator R é 0, e o Alfred paga 15,5%.

Conta por assinante por mês: preço − imposto − IA − Stripe (3,99% + R$ 0,39) − suporte − R$ 3 de infraestrutura. Custos de IA e suporte vêm de `03_unit_economics.csv`.

| Plano | Cenário | Anexo III (6%) | Anexo V (15,5%) | O repositório dizia (sem imposto) |
|---|---|---|---|---|
| Essencial R$ 97 | típico (IA R$ 41,75) | R$ 27,17 (28,0%) | **R$ 17,95 (18,5%)** | 34,0% |
| Essencial R$ 97 | pior caso (IA R$ 66) | R$ 2,92 (3,0%) | **−R$ 6,30 (−6,5%)** | 9,0% |
| Pro R$ 497 | típico (IA R$ 83,49) | R$ 300,47 (60,5%) | **R$ 253,25 (51,0%)** | 66,5% |
| Pro R$ 497 | pior caso (IA R$ 247,50) | R$ 136,46 (27,5%) | **R$ 89,24 (18,0%)** | 33,5% |

Consequências:

- **No Anexo V, o Essencial dá prejuízo no pior caso de IA.** O teto de US$ 0,40 por dia no Essencial precisa cair para cerca de US$ 0,30, ou o preço precisa subir.
- **Pagar um pró-labore pequeno pode baixar o imposto de 15,5% para 6%.** Com MRR de R$ 2.170, um pró-labore de cerca de R$ 610 dá Fator R de 28%. Há INSS sobre o pró-labore. **A decisão é do contador**, que também confirma o CNAE e o anexo.

### 6.3 Plano e preço por patente

| Patente | Valor por mês | Plano | Preço-teste | Margem bruta do Alfred, típica, Anexo V | Decisão |
|---|---|---|---|---|---|
| Soldado | R$ 173 | **Gratuito, sem chat de IA**, só com as contas, que não custam IA | R$ 0 | sem IA, o custo variável é de cerca de R$ 3 | Funil. **Não vender**: 20% do valor (R$ 35) não paga a IA (R$ 42). |
| Cabo | R$ 378 | **Essencial Lite**: 2 mensagens por dia, teto de US$ 0,15 por dia | R$ 67 | 67 − 10,39 − 16,70 (IA: 2 × 22 × 0,069 × 5,5) − 3,06 − 10 − 3 = **R$ 23,85 (35,6%)** | Vender. Fica dentro dos 10% a 20% do valor. |
| 3º Sargento | R$ 796 | **Essencial** | R$ 97 a R$ 147 | R$ 18 a R$ 60 (18% a 41%) | Vender. **Testar R$ 147**: é 18% do valor. |
| 2º Sargento | R$ 1.248 | Essencial a R$ 147, ou Pro de entrada | R$ 147 a R$ 247 | cerca de 40% a 55% | Vender |
| 1º Sargento | R$ 2.088 | **Pro** | R$ 397 a R$ 497 | R$ 173 (43,5%) a R$ 253 (51,0%) | Vender. É **o cliente que paga a conta**: o LTV/CAC do Pro é de 6,29 em `03_unit_economics.csv`. |
| Tenente | R$ 9.420 | Pro 5.000 SKUs, ou piloto pago | R$ 997 a R$ 1.884 | alta | **Agora não**: no máximo 1 piloto pago como parceiro de design, a partir do mês 4 |
| Capitão | R$ 24.090 | Enterprise | R$ 2.400 a R$ 4.800 | | **Agora não** |
| Coronel | R$ 55.900 | Enterprise | R$ 5.600 a R$ 11.200 | | **Agora não** |

### 6.4 Atender Oficiais agora? Não. Só Praças, do Cabo ao 1º Sargento.

Os motivos financeiros:

1. **Risco de responsabilidade maior que a receita.** Uma compra errada num Tenente (estoque de R$ 600 mil) pode custar mais que 5 anos de assinatura. Sem G9 (a previsão perde para a média móvel) e sem G11 (nenhuma loja real), não há como defender a recomendação.
2. **Os Oficiais estão fora do Simples.** Precisam de ICMS-ST, DIFAL, crédito de PIS e Cofins e CBS/IBS em 2027 na base de conhecimento. `07_nao_verificado.md` já diz que `knowledge/difal-icms-st.md` não foi revisado por contador.
3. **O custo de venda é outro.** Oficial compra por venda consultiva, com CAC provavelmente de R$ 5 mil ou mais (HIPÓTESE), e exige SLA e integração. A infraestrutura de hoje dá p95 de 62,5 s com 10 usuários (`auditoria_100usuarios/RELATORIO.md`).
4. **As Praças dão LTV/CAC suficiente se o Pro vender ao 1º Sargento**, e o CAC do Cabo e do 3º Sargento pode ser quase zero com conteúdo.

**Quando reavaliar:** com G1, G2, G9 e G11 aprovados, mais 3 lojas reais com backtest vencendo a média móvel, aí sim abrir 1 piloto Tenente.

### 6.5 Ponto de equilíbrio e caixa de 6 meses

O custo fixo é R$ 697,50 por mês:

- Vercel, US$ 20 × 5,5 = R$ 110;
- Supabase, US$ 25 × 5,5 = R$ 137,50;
- ferramentas, R$ 150 (HIPÓTESE do repositório);
- **contador do Alfred, R$ 300** (HIPÓTESE nova).

Não há pró-labore. Os preços da Vercel e do Supabase são DADOS de `03_premissas.csv`, consultados em 07/12/2026.

**Ponto de equilíbrio operacional (sem CAC):**

| Mix | Margem por assinante | Assinantes |
|---|---|---|
| 70% Essencial + 30% Pro, Anexo V | 0,7 × 17,95 + 0,3 × 253,25 = R$ 88,50 | 697,50 ÷ 88,50 = **8** |
| Só Essencial, Anexo V | R$ 17,95 | **39** |
| Só Essencial, Anexo III | R$ 27,17 | 26 |

**Caixa de 6 meses.** Premissas:

- assinantes conforme `visual/dados/projecao.csv`, cenário conservador: 10 → 16 (HIPÓTESE);
- CAC médio de R$ 660, que é 0,7 × 300 + 0,3 × 1.500 (HIPÓTESE do repositório);
- churn de 5,25%;
- gastos únicos de R$ 2.100: revisão de LGPD e contrato R$ 1.500, chamadas de teste de IA R$ 300, contador R$ 300 (HIPÓTESE).

| Mês | Assinantes | Resultado, típico, Anexo V | Caixa acumulado, típico, Anexo V | Caixa acumulado, típico, Anexo III | Caixa acumulado, pior caso de IA, Anexo V |
|---|---|---|---|---|---|
| 0 | 10 | −6.412 | −8.512 | −8.306 | −9.174 |
| 1 | 11 | −730 | −9.243 | −8.808 | −10.632 |
| 2 | 12 | −677 | −9.920 | −9.237 | −12.102 |
| 3 | 13 | −623 | −10.542 | −9.590 | −13.585 |
| 4 | 14 | −569 | −11.111 | −9.869 | −15.080 |
| 5 | 15 | −515 | −11.626 | −10.074 | −16.587 |
| 6 | 16 | −461 | **−12.088** | **−10.204** | **−18.106** |

Leitura:

- **Reserve de R$ 12 mil a R$ 18 mil para 6 meses.** Quase todo o rombo vem do CAC dos 10 pilotos do mês 0 (R$ 6,6 mil).
- Se os pilotos vierem por venda do próprio fundador, o CAC é tempo, não dinheiro, e o caixa queimado cai para cerca de R$ 5 mil.
- Com +8% ao mês, o caixa só fica positivo depois do mês 6, mesmo no cenário típico, porque o CAC de cada assinante novo (R$ 660) supera 7 meses de margem (R$ 88,50).
- **Payback real do mix: 7,5 meses.**

---

## 7. As contas de estoque do Alfred contra a prática

Código lido: `src/analysis.py`.

| Conta | Onde | Prática de mercado | Veredito |
|---|---|---|---|
| Curva ABC por faturamento acumulado: A até 80%, B até 95%, C o resto | `analysis.py:175-203` | Correta (Pareto por valor) | **OK.** Sugestão: oferecer também a ABC por **margem de contribuição**. Na seção 1, um SKU que fatura muito na Shopee a R$ 85 (32,8% de tarifa) pode ser A em faturamento e C em lucro. |
| Estoque de segurança = z × σ da demanda diária × √lead time, com z = 1,645, 1,282 e 1,036 (níveis de serviço de 95%, 90% e 85%) | `analysis.py:57, 74-81` | Fórmula clássica, correta para lead time fixo | **Parcial.** Ignora a variação do lead time. A forma completa é z × √(LT × σd² + d² × σLT²). Fornecedor importado ou com atraso fica com segurança subestimada. O código já guarda o lead time máximo (`:84-99`) e pode usar a diferença entre o máximo e o médio como σLT aproximado. |
| Fallback para SKU novo (pico × lead time máximo − demanda × lead time), com teto de z = 1,65 e coeficiente de variação 1 | `analysis.py:84-99` | Razoável e conservador | OK |
| Ponto de pedido = velocidade de referência × lead time + segurança | `analysis.py:490-493` | Correto | OK. A velocidade pondera 7, 14 e 30 dias com pesos 0,5, 0,3 e 0,2 (`:36`). Com ruptura recente, a venda observada cai e o ponto de pedido cai junto. **Corrigir a demanda nos dias sem estoque** (já apontado no G9). |
| Cobertura = estoque ÷ velocidade; excesso acima de 60 dias; alvo de 30 dias | `analysis.py:261-266, 44-45` | Correto | OK. Sugestão: tornar os 60 dias configuráveis por categoria (moda sazonal tem outro limite). |

A conferência independente de 6 casos de 6 (`00_VEREDITO.md`) confirma que a regra de reposição está certa. O problema está na **previsão de entrada** (G9), não na fórmula.

## 8. O que não consegui verificar e como verificar

| Item | Como verificar |
|---|---|
| Tabela do Anexo I na fonte primária | Abrir planalto.gov.br/ccivil_03/leis/lcp/lcp123.htm, que está bloqueado nesta sessão. A tabela da seção 1.2 foi confirmada por 5 fontes secundárias e pela página do Senado. |
| Tarifas oficiais de Mercado Livre, Shopee, Amazon e Magalu | Usar o simulador de custos do Mercado Livre, a Central de Educação do Vendedor da Shopee, o Seller Central da Amazon e o Seller Center do Magalu, numa conta de teste |
| Stripe Brasil e Pagar.me | stripe.com/br/pricing (precisa liberar o host) e cotação da Pagar.me |
| Teto do MEI, adicional de IRPJ e limite do Lucro Presumido (R$ 78 milhões) | Com o contador, ou em gov.br e na Lei 9.718/1998 |
| CMV, mídia e custo fixo de cada patente | Perguntar nas 5 a 10 conversas de `docs/OFERTAS.md` |
| Lojas por faixa de faturamento | NuvemCommerce 2026, ou dados da Receita sobre optantes do Simples |
| Anexo III ou V do Alfred e CNAE | Contador, antes da primeira cobrança |

## 9. Próximos passos (24 a 72 horas)

1. **Em 24 horas:** contratar ou consultar um contador para o próprio Alfred: CNAE, Anexo III ou V, Fator R e pró-labore mínimo. A diferença é de 9,5 pontos de margem.
2. **Em 24 horas:** baixar o teto de IA do Essencial para cerca de US$ 0,30 por dia, ou testar o preço de R$ 147, antes de qualquer cobrança real. A troca é de configuração (`ALFRED_TETO_IA_POR_PRICE`) e fica com o CTO.
3. **Em 48 horas:** com uma chave de teste, rodar de 3 a 5 chamadas reais e trocar o US$ 0,069 por mensagem, que é HIPÓTESE, pelo valor medido. Depois rodar de novo a seção 6.2.
4. **Em 72 horas:** em 3 conversas com lojistas do Cabo ao 1º Sargento, perguntar CMV, mix de canais, gasto com mídia e horas por semana em compras. Esses números substituem as hipóteses da seção 1.3.
5. **Em 72 horas:** decidir a régua da lacuna de R$ 200 mil a R$ 500 mil (seção 1.7). É uma decisão do fundador.
