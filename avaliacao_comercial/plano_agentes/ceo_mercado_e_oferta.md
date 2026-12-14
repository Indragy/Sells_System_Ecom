# CEO: mercado e oferta por patente

**Autor:** comitê do Alfred, papel de CEO (skill `ceo-saas-startup`).
**Data:** 14/12/2026.
**Escopo:** as 6 perguntas de `PROMPT.md`. As perguntas 2 (mercado) e 6 (oferta) têm profundidade; nas outras dou a visão de negócio e aponto o CTO e o financeiro para os detalhes.
**Regras cumpridas:** não alterei código, não fiz deploy, commit nem push e não usei dado real de loja.

## Como ler este documento

| Marca | Significado |
|---|---|
| **DADO** | Número publicado por uma fonte, com link e data de consulta. |
| **DADO (trecho)** | Número lido no trecho que o buscador mostrou da página citada. A página não foi aberta (ver "Limites da pesquisa"). |
| **HIPÓTESE** | Premissa minha. O método vem junto. |
| **NÃO VERIFICADO** | Não consegui confirmar. Digo como verificar. |

### Limites da pesquisa

- **Data de consulta:** todas as buscas foram feitas em **14/12/2026**.
- **Leitura das páginas:** o WebFetch falhou com `ENOTFOUND` em todos os domínios testados (bling.com.br, upseller.com, site.nuvemshop.com.br, gironews.com, jornalgrandebahia.com.br), porque a rede da sessão não libera esses hosts. Por isso, todo número abaixo veio do **trecho do buscador** (WebSearch) da página citada.
- **Antes de pôr número em material de venda:** abra o link e confirme.
- **Grafo do repositório:** o `graphify` não está instalado (`command not found`), então a regra de consultar o grafo não pôde ser cumprida. Também não li código fonte. Este documento usa só os relatórios de `avaliacao_comercial/` e `docs/OFERTAS.md`.

---

## Veredito do CEO (resumo)

1. **O público "iniciante de baixo faturamento" não paga a conta.**
   - Para Soldado e Cabo, o valor que o Alfred gera fica entre R$ 100 e R$ 400 por mês (HIPÓTESE, conta na seção 6).
   - 10% a 20% disso dá R$ 10 a R$ 80 por mês.
   - O custo variável atual do Essencial é de cerca de R$ 64 por conta por mês (`03_unit_economics.md`: margem de 34% sobre R$ 97).
   - **Conclusão:** Soldado e Cabo servem como topo de funil, não como receita.
2. **Patente para atacar primeiro: os 3º e 2º Sargentos (R$ 30 mil a R$ 100 mil por mês), somando a lacuna de R$ 20 a 30 mil.**
   - É o maior grupo em que o valor em R$ paga um preço de R$ 147 a R$ 297.
   - O dono ainda decide a compra no olho, sem comprador dedicado.
   - Usa ERP de entrada (Bling Mercúrio ou Titânio, UpSeller grátis), cuja sugestão de compra é por estoque mínimo.
   - Na estimativa central são cerca de **100 mil lojistas** (HIPÓTESE), ou uns **60 mil** depois de filtrar quem revende estoque próprio.
3. **Oficiais: não agora.** Só 1 a 3 Tenentes como pilotos pagos de "design partner", e só depois de fechados G1, G3, G4 e G8. Motivos na seção 6.4.
4. **O risco competitivo aumentou desde 07/12.**
   - O Bling já tem conector MCP oficial no Claude: o lojista pergunta "o que está quase zerando" ao Claude dentro do Bling.
   - A Olist tem a assistente Lis no ERP.
   - O UpSeller dá sugestão de compra de graça.
   - O chat com IA virou commodity. O Alfred só se defende como **dono do fluxo de compra**, com prova em R$ por loja (backtest que vença a média móvel), custo de importação e caixa, e integração com o ERP em vez de planilha.

---

## Pergunta 1: margens de lucro por patente (visão do CEO)

A tabela completa de margens por patente é entrega do gerente financeiro (`financeiro_margens_e_unit_economics.md` e `margens_por_patente.csv`). Aqui ficam os insumos públicos que encontrei e a conta-modelo de uma patente.

### 1.1 Taxas encontradas

| Item | Valor | Origem | Fonte (consulta em 14/12/2026) |
|---|---|---|---|
| Mercado Livre, Clássico | 10% a 14% por venda, conforme categoria | DADO (trecho, vários guias de 2026) | [ruacep.com.br](https://www.ruacep.com.br/guias/ecommerce/comissao-marketplace-ml-amazon-shopee-magalu-2026/), [gosmarter.com.br (set/2026)](https://gosmarter.com.br/blog/como-calcular-custos-mercado-livre/) |
| Mercado Livre, Premium | 15% a 19% | DADO (trecho) | idem |
| Mercado Livre, custo fixo | tarifa por peso e faixa de preço, que teria substituído o custo fixo abaixo de R$ 79 em março de 2026 | NÃO VERIFICADO: as fontes divergem | conferir na calculadora oficial do ML |
| Shopee, CNPJ, item até R$ 79,99 | 20% + R$ 4,50 (tabela vigente desde 01/03/2026, dado de 01/10/2026) | DADO (trecho) | [viniensina.com.br/taxa-da-shopee](https://viniensina.com.br/taxa-da-shopee/), [centraldovarejo.com.br](https://centraldovarejo.com.br/como-vender-na-shopee-em-2026-e-quanto-custa-por-venda/) |
| Shopee, R$ 80 a R$ 99,99 | 14% + R$ 16 | DADO (trecho) | idem |
| Amazon e Magalu | não consultado nesta rodada | NÃO VERIFICADO | o financeiro cobre |
| Nuvemshop (taxa por venda fora do Nuvem Pago) | 2% no Essencial, 1% no Impulso, 0,7% no Escala; R$ 0 com o Nuvem Pago | DADO (trecho) | [nuvemshop.com.br/planos-e-precos](https://www.nuvemshop.com.br/planos-e-precos) |

### 1.2 Simples Nacional, Anexo I (comércio)

- **Fórmula:** alíquota efetiva = (RBT12 × nominal − parcela a deduzir) ÷ RBT12.
- **Fontes:**
  - faixas 1, 2, 3 e 6: DADO (trecho), [Serasa Experian](https://www.serasaexperian.com.br/conteudos/anexo-i-do-simples-nacional/) e [Agilize, "Anexo I 2026"](https://artigos.agilize.com.br/anexo-i-simples-nacional-2026/);
  - faixas 4 e 5: texto da LC 123/2006 (redação da LC 155/2016). Não apareceram no trecho; **conferir no Planalto**.
- **Para 2027 e 2028:** há tabela nova no Senado ([legis.senado.leg.br](https://legis.senado.leg.br/norma/40180341/publicacao/40181079)). NÃO VERIFICADA.

| Faixa (RBT12) | Nominal | Deduzir | Patente no ponto médio | RBT12 do ponto médio | Efetiva |
|---|---|---|---|---|---|
| até R$ 180 mil | 4,0% | 0 | Cabo (R$ 15 mil/mês) | R$ 180 mil | **4,00%** |
| R$ 180 mil a 360 mil | 7,3% | R$ 5.940 | lacuna 20 a 30 mil (R$ 25 mil/mês) | R$ 300 mil | 5,32% |
| R$ 360 mil a 720 mil | 9,5% | R$ 13.860 | 3º Sargento (R$ 45 mil/mês) | R$ 540 mil | **6,93%** |
| R$ 720 mil a 1,8 mi | 10,7% | R$ 22.500 | 2º Sargento (R$ 85 mil/mês) | R$ 1,02 mi | **8,49%** |
| R$ 720 mil a 1,8 mi | 10,7% | R$ 22.500 | 1º Sargento (R$ 150 mil/mês) | R$ 1,80 mi | **9,45%** |
| R$ 1,8 mi a 3,6 mi | 14,3% | R$ 87.300 | lacuna 200 a 500 mil (R$ 250 mil/mês) | R$ 3,0 mi | 11,39% |
| R$ 3,6 mi a 4,8 mi | 19,0% | R$ 378.000 | (R$ 350 mil/mês) | R$ 4,2 mi | 10,00% |

- **MEI:**
  - o teto de 2026 segue em **R$ 81 mil por ano**, cerca de R$ 6,75 mil por mês (DADO (trecho): [gov.br/memp, teto do MEI](https://www.gov.br/memp/pt-br/teto-do-mei); [meutudo.com.br, 12/05/2026](https://meutudo.com.br/blog/noticias/2026/05/12/ministerio-confirma-que-limite-de-faturamento-do-mei-nao-muda-em-2026/));
  - a Câmara aprovou R$ 110 mil em 2027 e R$ 140 mil em 2028 ([Fenacon](https://fenacon.org.br/noticias/camara-aprova-aumento-do-limite-de-faturamento-do-mei-e-perdao-de-dividas/)); a sanção NÃO foi VERIFICADA;
  - o Soldado (R$ 2 a 5 mil por mês, ou R$ 24 a 60 mil por ano) cabe no MEI.
- **Oficiais:** do Tenente para cima (R$ 6 mi por ano ou mais) a loja **está fora do Simples** (teto de R$ 4,8 mi), em Lucro Presumido ou Real. A tributação passa a ser outro produto, e esse é mais um motivo para não atender Oficiais agora.

### 1.3 Conta-modelo: 3º Sargento vendendo no ML Clássico

Todas as premissas são HIPÓTESE; o financeiro substitui pelos números pesquisados.

| Linha | % da receita | Origem |
|---|---|---|
| Receita bruta | 100% | |
| CMV (produto + frete de entrada) | 55% | HIPÓTESE |
| **Margem bruta** | **45%** | |
| Comissão ML Clássico | 12% | DADO: meio da faixa de 10% a 14% |
| Frete subsidiado pelo vendedor | 6% | HIPÓTESE |
| Simples (3ª faixa, efetiva) | 6,9% | DADO, conta acima |
| Devolução e perdas | 2% | HIPÓTESE |
| Mídia paga (ads do marketplace) | 5% | HIPÓTESE |
| **Margem de contribuição** | **13,1%** | |
| Fixos (pessoas, ferramentas, contador) | 6% | HIPÓTESE |
| **Margem líquida** | **~7%** | |

**Leitura de negócio:** com margem líquida de um dígito, 1 ponto de ruptura ou de estoque parado pesa muito. É essa a dor que o Alfred vende, e a promessa precisa vir em R$, não em "IA".

---

## Pergunta 2: pesquisa de mercado (em profundidade)

### 2.1 Tamanho do e-commerce brasileiro

| Indicador | Valor | Origem | Fonte (consulta em 14/12/2026) |
|---|---|---|---|
| Faturamento do e-commerce em 2025 | **R$ 235,5 bi** (+15,3%), 438,9 mi de pedidos, tíquete de R$ 536,6 | DADO (trecho), ABIACOM (ex-ABComm) | [gironews.com](https://gironews.com/varejo-digital/e-commerce-brasileiro-fatura-r-2355-bilhoes-em-2025/), [mercadoeconsumo.com.br, 16/02/2026](https://mercadoeconsumo.com.br/16/02/2026/ecommerce/e-commerce-cresce-15-no-brasil-e-se-aproxima-de-r-260-bilhoes-em-2026/) |
| Projeção para 2026 | R$ 258 a 260 bi (+10%); revisão de ago/2026: acima de R$ 260 bi e 460,9 mi de pedidos | DADO (trecho), ABIACOM | idem; [timesbrasil.com.br](https://timesbrasil.com.br/empresas-e-negocios/e-commerce-deve-atingir-quase-r-260-bilhoes-em-2026-projeta-entidade/) |
| 1º semestre de 2026, ABIACOM | R$ 125 bi | DADO (trecho) | [mercadoeconsumo.com.br, 11/08/2026](https://mercadoeconsumo.com.br/11/08/2026/ecommerce/e-commerce-brasileiro-movimenta-r-125-bilhoes-e-cresce-2437-no-1o-semestre/) |
| 1º semestre de 2026, Confi/Neotrust | R$ 208,4 bi; a metodologia é diferente e o número **não é comparável** ao da ABIACOM | DADO (trecho) | [meioemensagem.com.br](https://www.meioemensagem.com.br/marketing/e-commerce-brasileiro-fatura-r-2084-bilhoes-no-1o-semestre) |
| Projeção para 2029 | R$ 343 bi | DADO (trecho), ABComm | mesmo resultado de busca da linha 1 |
| Vendas online de pequenos negócios | de R$ 5 bi (2019) para **R$ 67 bi (2024)** | DADO (trecho), Sebrae | [agenciasebrae.com.br](https://agenciasebrae.com.br/dados/e-commerce-ganha-mais-de-20-milhoes-de-consumidores-e-amplia-oportunidades-a-pequenos-negocios/) |
| Crescimento das PMEs no e-commerce em 2025 | **+77%**, o maior entre os perfis de vendedor | DADO (trecho), Loggi, Mapa da Logística | [mercadoeconsumo.com.br, 22/01/2026](https://mercadoeconsumo.com.br/22/01/2026/ecommerce/pmes-lideram-crescimento-do-e-commerce-e-avancam-77-em-2025/) |
| GMV do Mercado Livre (todos os países) em 2025 | US$ 65 bi (R$ 334,8 bi), +26%; o Brasil é o maior mercado, mas o GMV por país não é aberto | DADO (trecho) | [mobiletime.com.br, 25/02/2026](https://www.mobiletime.com.br/noticias/25/02/2026/mercado-livre-2025-2) |

**Número de lojas e vendedores:**

| Indicador | Valor | Origem | Fonte |
|---|---|---|---|
| Lojas virtuais (sites), BigDataCorp | cerca de **2,1 mi em 2026**, contra 2,24 mi em 2024: primeira queda da série, iniciada em 2014 | DADO (trecho), 11ª edição, divulgada em 25/03/2026 | [jornalgrandebahia.com.br](https://jornalgrandebahia.com.br/2026/03/e-commerce-brasileiro-encolhe-pela-primeira-vez-em-uma-decada-e-sinaliza-fase-de-maturidade-do-setor/), [seucreditodigital.com.br](https://seucreditodigital.com.br/e-commerce-brasileiro-prioriza-qualidade/) |
| Perfil das lojas, BigDataCorp | ~74% recebem menos de 10 mil visitas por mês; 78,88% vendem sobretudo itens abaixo de R$ 100; ~86% faturam até R$ 5 mi por ano (faturamento da empresa, não só online) | DADO (trecho) | idem |
| Faixas antigas, PayPal + BigDataCorp 2022 | 48% faturam até R$ 250 mil por ano (≈ R$ 20,8 mil por mês); 65% até R$ 1 mi por ano (≈ R$ 83 mil por mês); total de 1,6 mi de lojas | DADO (trecho), **2022, desatualizado** | [mercadoeconsumo.com.br, 30/10/2022](https://mercadoeconsumo.com.br/30/10/2022/ecommerce/paypal-65-dos-e-commerces-brasileiros-faturam-ate-r-1-milhao-ao-ano/) |
| Vendedores PME ativos no Mercado Livre | **~627 mil** venderam ativamente em 2025 (Relatório Efeito Meli 2026); o ecossistema soma 5,8 mi de PMEs (base 2024) | DADO (trecho) | [mercadoeconsumo.com.br, 01/09/2026](https://mercadoeconsumo.com.br/01/09/2026/ecommerce/mercado-livre-movimenta-r-731-bilhoes-na-economia-brasileira-em-2025/), [istoedinheiro.com.br](https://istoedinheiro.com.br/mercado-livre-pmes-pib) |
| Vendedores brasileiros na Shopee | mais de **3 mi cadastrados** (não são ativos); vendedores locais fazem mais de 90% das vendas | DADO (trecho), da própria Shopee | [shopee.com.br/blog](https://shopee.com.br/blog/shopee-registra-mais-de-3-milhoes-de-vendedores-brasileiros/) |
| Lojas na Nuvemshop | mais de 180 mil na América Latina (mais de 100 mil no Brasil, número de marketing); R$ 6,5 bi vendidos em 2025 | DADO (trecho) | [nuvemshop.com.br/quem-somos](https://www.nuvemshop.com.br/quem-somos), [centraldovarejo.com.br](https://centraldovarejo.com.br/nuvemcommerce-2026-revela-a-era-da-eficiencia-e-do-comercio-agentico/) |
| Tamanho das equipes de PMEs online | 7 em cada 10 têm **1 pessoa só**; 27% têm de 2 a 5 colaboradores | DADO (trecho), Nuvemshop, fev/2024 | [mercadoeconsumo.com.br, 16/02/2024](https://mercadoeconsumo.com.br/16/02/2024/noticias/empreendedorismo-digital-7-em-cada-10-pmes-online-sao-compostas-por-apenas-uma-pessoa/) |
| Lojas Nuvemshop acima de R$ 20 mil por mês | 62% fabricam o próprio produto; 69% têm a loja própria como canal principal | DADO (trecho), NuvemCommerce 2026 | [ecommercenapratica.com](https://ecommercenapratica.com/blog/dados-do-ecommerce/) |
| Empresas no Simples e MEIs | 7.348.088 no Simples e 16.291.125 MEIs (levantamento da Receita citado em set/2025) | DADO (trecho) | [reformatributaria.com](https://www.reformatributaria.com/brasil/286-das-empresas-estao-no-simples-so-230-mil-estao-no-lucro-real/) |
| Varejo pequeno de SP (inclui loja física) | 67% faturam até R$ 10 mil por mês | DADO (trecho), Sebrae-SP 2025 | [abcdoabc.com.br](https://www.abcdoabc.com.br/maioria-pequeno-varejo-fatura-ate-10mil-mensais/) |

**O que NÃO existe publicado:** nenhuma fonte primária dá o número de lojistas online por faixa de faturamento **mensal online** em 2025 ou 2026. A única régua por faixa (PayPal/BigDataCorp) é de 2022, mede o faturamento total da empresa dona do site e não inclui quem só vende em marketplace. Por isso a contagem por patente abaixo é **HIPÓTESE**.

### 2.2 Lacunas da régua de patentes

Não mudei a régua. Aponto os problemas e proponho como tratar; a decisão é do fundador.

| Problema | Onde |
|---|---|
| Lacunas | R$ 5 a 10 mil; R$ 20 a 30 mil; R$ 60 a 70 mil; R$ 200 a 500 mil |
| Abaixo do piso | menos de R$ 2 mil por mês (hobby ou teste): ~40% dos vendedores na estimativa central |
| Acima do teto | mais de R$ 15 mi por mês (grandes varejistas) |
| Sobreposições | R$ 100 mil está no teto do 2º Sargento e no piso do 1º; o Tenente "de R$ 500 mil a mais de 1 milhão" invade o Capitão (R$ 1 a 5 mi) |
| Fronteiras fiscais que a régua ignora | MEI ≤ R$ 6,75 mil por mês; ME ≤ R$ 30 mil por mês (R$ 360 mil por ano); Simples ≤ R$ 400 mil por mês (R$ 4,8 mi por ano) |

**Proposta (escolha do fundador):**

- **A, recomendada: tratar cada patente como "piso até o próximo piso".**
  - Soldado: R$ 2 mil a < R$ 10 mil
  - Cabo: R$ 10 mil a < R$ 30 mil
  - 3º Sargento: R$ 30 mil a < R$ 70 mil
  - 2º Sargento: R$ 70 mil a < R$ 100 mil
  - 1º Sargento: R$ 100 mil a < R$ 500 mil
  - Tenente: R$ 500 mil a < R$ 1 mi
  - Capitão: R$ 1 a < 5 mi
  - Coronel: R$ 5 a 15 mi

  Isso fecha as lacunas sem criar patente nova e mantém a hierarquia: quem cresce "ainda não foi promovido".
- **B: criar patentes intermediárias** (por exemplo "Subtenente" para R$ 200 a 500 mil). A lacuna de R$ 200 a 500 mil é grande: cerca de 7,6 mil lojistas na estimativa central, e a mais rica em R$ entre as Praças.
- **C: usar também o número de SKUs.** Para o Alfred, a complexidade de compra (SKUs, fornecedores, importação) prevê o valor melhor do que o faturamento.

As contagens abaixo mostram as lacunas **separadas**, para o fundador ver o efeito de cada opção.

### 2.3 Quantos lojistas existem em cada patente (HIPÓTESE, com método)

**Método.**

1. **Universo de lojistas ativos (U)** = vendedores com venda recorrente em marketplace ou loja própria.
   - Âncora DADO: ~627 mil PMEs ativas no Mercado Livre em 2025.
   - Some quem vende só na Shopee ou em loja própria e desconte quem está nos dois canais. HIPÓTESE: +10% a +110%.
   - U = **0,7 mi (baixo), 1,0 mi (central), 1,3 mi (alto)**.
   - Não usei os 2,1 mi de sites da BigDataCorp nem os 3 mi de cadastros da Shopee como U, porque incluem lojas paradas e contas inativas.
2. **Distribuição do faturamento mensal online:** log-normal, a forma padrão para tamanho de empresas.
   - Calibração 1: média por vendedor de R$ 15 a 21 mil por mês, quando se divide o GMV brasileiro do ML (HIPÓTESE: ~45% a 50% dos R$ 334,8 bi globais) pelos 627 mil ativos. Cada vendedor também vende fora do ML.
   - Calibração 2: média de ~R$ 5,4 mil por mês por loja Nuvemshop (R$ 6,5 bi ÷ ~100 mil lojas ÷ 12), um piso para a mediana.
   - Calibração 3: o selo MercadoLíder Platinum exige ~R$ 296 mil por trimestre, cerca de R$ 99 mil por mês (DADO (trecho), [ecommercenapratica.com](https://ecommercenapratica.com/blog/o-que-e-mercadolider)). Só uma pequena fração dos vendedores chega lá.
   - Parâmetros: mediana de R$ 2,5 mil, 3 mil e 3 mil; desvio log (σ) de 1,6, 1,8 e 1,9 (baixo, central, alto).
3. **Teste de sanidade:** o GMV somado de todos os lojistas tem de ficar abaixo dos R$ 235,5 bi da ABIACOM, que também incluem o 1P dos grandes varejistas.
   - Cenário baixo: R$ 76 bi por ano.
   - Cenário central: **R$ 182 bi** por ano (77% do mercado, plausível porque marketplace e 1P se sobrepõem nas métricas).
   - Cenário alto: R$ 285 bi por ano, **acima** do mercado; é teto e superestima.
4. **Script:** `/tmp/claude-0/s/630762311606/scratchpad/est2.py`, fora do repositório e temporário. Reproduz a tabela com `statistics.NormalDist`.

| Patente | Faixa mensal | Baixo (0,7 mi) | **Central (1,0 mi)** | Alto (1,3 mi) | % no central | GMV/ano no central |
|---|---|---|---|---|---|---|
| (abaixo do piso) | < R$ 2 mil | 311 mil | 411 mil | 540 mil | 41,1% | R$ 3,9 bi |
| Soldado | R$ 2 a 5 mil | 156 mil | **201 mil** | 248 mil | 20,1% | R$ 7,9 bi |
| *lacuna* | R$ 5 a 10 mil | 98 mil | 136 mil | 170 mil | 13,7% | R$ 11,7 bi |
| Cabo | R$ 10 a 20 mil | 67 mil | **106 mil** | 135 mil | 10,6% | R$ 18,0 bi |
| *lacuna* | R$ 20 a 30 mil | 26 mil | 46 mil | 60 mil | 4,6% | R$ 13,4 bi |
| 3º Sargento | R$ 30 a 60 mil | 26 mil | **52 mil** | 72 mil | 5,2% | R$ 26,3 bi |
| *lacuna* | R$ 60 a 70 mil | 3 mil | 8 mil | 11 mil | 0,8% | R$ 6,2 bi |
| 2º Sargento | R$ 70 a 100 mil | 6 mil | **14 mil** | 21 mil | 1,4% | R$ 14,3 bi |
| 1º Sargento | R$ 100 a 200 mil | 5 mil | **16 mil** | 25 mil | 1,6% | R$ 26,2 bi |
| *lacuna* | R$ 200 a 500 mil | 1,8 mil | 7,6 mil | 13 mil | 0,8% | R$ 27,0 bi |
| Tenente | R$ 500 mil a 1 mi | 0,3 mil | **1,6 mil** | 3,2 mil | 0,16% | R$ 13,1 bi |
| Capitão | R$ 1 a 5 mi | < 0,1 mil | **0,6 mil** | 1,4 mil | 0,06% | R$ 12,1 bi |
| Coronel | R$ 5 a 15 mi | ~0 | **~20** | ~60 | 0,00% | R$ 1,5 bi |

**Cuidados com essa tabela:**

- A log-normal tende a **subestimar a cauda de cima**: Tenente, Capitão e Coronel podem ser 2 a 5 vezes mais numerosos. Para os Oficiais, a contagem certa vem de lista nominal (ranking de sellers, Nubimetrics), não de modelo. NÃO VERIFICADO.
- **Na prática, as Praças de cima concentram tanto GMV quanto os Oficiais.** No cenário central, o 3º Sargento sozinho soma R$ 26 bi, e do 3º ao 1º Sargento, com as lacunas, são cerca de R$ 113 bi.
- **Como verificar:**
  1. comprar ou pedir à Nubimetrics ou à Real Trends a distribuição de vendedores por faturamento no ML;
  2. pedir à Nuvemshop o PDF completo do NuvemCommerce 2026, que segmenta lojistas por faturamento (o host `site.nuvemshop.com.br` precisa ser liberado na rede da sessão);
  3. perguntar a faixa de faturamento nas 10 conversas de validação.

**Mercado endereçável do Alfred (HIPÓTESE):**

| Camada | Conta | Central |
|---|---|---|
| Praças com estoque relevante (Cabo ao 1º Sargento, com as lacunas de 20 a 30 e de 60 a 70 mil) | 106 + 46 + 52 + 8 + 14 + 16 mil | ~242 mil |
| Filtro: revende estoque próprio (não é dropshipping nem só fabricação) | × 60% (HIPÓTESE; entre as lojas próprias acima de R$ 20 mil, 62% fabricam, mas no marketplace a revenda domina) | ~145 mil |
| **Patentes da cabeça de ponte (3º Sargento + lacuna de 20 a 30 + lacuna de 60 a 70 + 2º Sargento)** | (46 + 52 + 8 + 14 mil) × 60% | **~72 mil** |
| Receita potencial da cabeça de ponte | 72 mil × ARPA de R$ 200 (HIPÓTESE) × 12 | **~R$ 173 mi por ano** |
| Meta realista em 12 meses (SOM) | 0,2% a 0,4% da cabeça de ponte | **150 a 300 clientes** |

### 2.4 Concorrentes e preços

Todos os preços foram consultados em 14/12/2026 pelo trecho do buscador. Nenhuma página de preço oficial foi aberta (ver "Limites da pesquisa").

| Concorrente | Tipo | Preço mensal | Origem | O que faz de reposição ou IA | Fonte |
|---|---|---|---|---|---|
| **Bling** | ERP | Cobalto R$ 55; Mercúrio R$ 110; Titânio R$ 185; Platina R$ 450; Diamante R$ 650. O blog oficial diz "a partir de R$ 45" no anual | DADO (trecho) de terceiro (GoSmarter, mai/2026, citando o site do Bling); **conferir em bling.com.br** | alerta de estoque mínimo e ordem de compra; assistente de IA (lista de espera); **conector MCP oficial no Claude**, com o texto do Bling dizendo que está "incluído em todos os planos" | [gosmarter.com.br](https://gosmarter.com.br/bling-para-marketplace/), [blog.bling.com.br/claude-bling-mcp](https://blog.bling.com.br/claude-bling-mcp/), [claude.com/connectors/bling-mcp](https://claude.com/connectors/bling-mcp) |
| **Olist ERP (Tiny)** | ERP | Avance ~R$ 49; Construa ~R$ 119; Impulsione ~R$ 259; Domine ~R$ 639 (equivalente mensal no anual); "a partir de R$ 55,90" na loja de apps da Nuvemshop | DADO (trecho) de terceiro | "Necessidade de compras"; agentes de IA e a assistente **Lis** no ERP (jul/2025); a Olist diz ter mais de 30 agentes de IA | [gosmarter.com.br](https://gosmarter.com.br/tiny-erp-para-e-commerce/), [nuvemshop.com.br/loja-aplicativos-nuvem/olist-erp](https://www.nuvemshop.com.br/loja-aplicativos-nuvem/olist-erp), [bloomberglinea.com.br](https://www.bloomberglinea.com.br/startups/olist-poe-ia-no-centro-da-estrategia-cresce-65-e-quer-criar-modelos-proprietarios/) |
| **UpSeller** | integrador e ERP | **plano grátis vitalício** para a maioria das PMEs; pagos só para grandes operações, preço não público no trecho | DADO (trecho), central de ajuda oficial | **Sugestão de Compra** com trânsito, regras de fornecedor e geração de pedido (já registrado no G14) | [upseller.com/pt/help-doc-article-3326](https://www.upseller.com/pt/help-doc-article-3326), [upseller.com/pt/pricing](https://upseller.com/pt/pricing/) |
| **Omie** | ERP | ERP Padrão a partir de **R$ 309** (página oficial, atualizada em 11/09/2026), com preço por receita bruta mensal; Multivarejo a partir de R$ 419 | DADO (trecho) | **Omie.Hub mostra a recomendação de reposição do Full do ML** (quantidade e urgência) | [omie.com.br/precos](https://www.omie.com.br/precos/index.md), [ajuda.omie.com.br](https://ajuda.omie.com.br/pt-BR/articles/18492765-consultando-as-recomendacoes-de-reposicao-do-full-no-mercado-livre-via-omie-hub) |
| **Conta Azul** | ERP financeiro | MEI a partir de R$ 179,90 (anual); Controle a partir de R$ 349,90; Performance a partir de R$ 799,90 | DADO (trecho), Serasa (preço de set/2026) e comparativo | estoque e financeiro; sugestão de compra com IA não encontrada (NÃO VERIFICADO) | [serasaexperian.com.br](https://www.serasaexperian.com.br/conteudos/plataformas-gestao-financeira-melhor-custo-beneficio/), [quasa.io](https://quasa.io/pt/media/omie-ou-conta-azul-faturamento-e-estoque-podem-dobrar-o-custo-do-erp) |
| **Nuvemshop** | plataforma de loja | Começo grátis; Essencial R$ 69 (R$ 59 no anual); Impulso R$ 164; Escala R$ 449; Next sob proposta | DADO (trecho), página oficial | loja e logística; não é sugestão de compra | [nuvemshop.com.br/planos-e-precos](https://www.nuvemshop.com.br/planos-e-precos) |
| **Mercado Livre** | marketplace | — | DADO (trecho), documentação oficial | **recomendação de reposição para o Full**, com quantidade sugerida e prazo, por API. Se é grátis: NÃO VERIFICADO | [developers.mercadolivre.com.br](https://developers.mercadolivre.com.br/planejamento-de-reposicao-para-fulfilment) |
| **Magiic** | reposição do Full | preço não encontrado | NÃO VERIFICADO | reposição do Full do ML (G14) | [magiic.com.br](https://magiic.com.br/blog/reposicao-de-estoque-mercado-livre-full-magic) |
| **Nubimetrics** | BI do ML | preço não público ("fale com vendas") | DADO (trecho) de página de concorrente | inteligência de mercado e de anúncio | [jaguarsheet.com](https://jaguarsheet.com/pt/comparar/nubimetrics-vs-pluga) |
| Ideris, Anymarket, Nexaas | integradores e OMS | preço só sob consulta | DADO (trecho) | integração e preço; reposição como tema | [blog.bling.com.br/ideris-o-que-e](https://blog.bling.com.br/ideris-o-que-e/), [nexaas.com](https://www.nexaas.com/en/order-management-system) |
| Kondado e servidores MCP de terceiros | dados do Bling no chat | não consultado | — | "converse com seus dados do Bling" | [kondado.io/en/ia/bling](https://kondado.io/en/ia/bling/) |

**Leitura de negócio:**

1. **Sugestão de compra já vem de graça** em três lugares que o lojista usa: UpSeller (grátis), a recomendação do Full no próprio ML e o Omie.Hub. No Bling e no Tiny ela vem como recurso do ERP que ele já paga.
2. **"Converse com seu estoque" também virou commodity:** Bling MCP no Claude, a Lis da Olist, Kondado. O lojista do 2º Sargento para cima que já usa Bling consegue perguntar "o que comprar" a um chatbot genérico, sem o Alfred.
3. **O que nenhum deles comprova publicamente:**
   - a **qualidade** da sugestão em R$ (backtest na loja do cliente);
   - a compra que leva em conta **caixa disponível + lote mínimo + prazo de importação + custo de importação nacionalizado**;
   - uma explicação que **ensina** o lojista a decidir.
   - Esse é o espaço do Alfred. Mas hoje a previsão perde para a média móvel (G9). **Sem corrigir o G9, o Alfred não tem argumento contra o grátis.**

### 2.5 Quanto cada patente paga hoje em ferramentas (HIPÓTESE montada com preços DADO)

**Método:** pacote típico por patente = ERP + plataforma de loja + extras. Os preços vêm da tabela 2.4. A composição do pacote é HIPÓTESE. Não inclui contador, comissão de marketplace, ads nem salários.

| Patente | Pacote típico (HIPÓTESE) | Faixa de gasto mensal |
|---|---|---|
| Soldado | UpSeller grátis ou Bling Cobalto (R$ 55); só marketplace ou Nuvemshop Começo (grátis) | **R$ 0 a 60** |
| Cabo | Bling Mercúrio (R$ 110) ou Tiny Construa (~R$ 119); Nuvemshop Essencial (R$ 69) ou Impulso (R$ 164) | **R$ 110 a 280** |
| 3º Sargento | Bling Titânio (R$ 185) ou Tiny Impulsione (~R$ 259); Nuvemshop Impulso ou Escala (R$ 164 a 449) | **R$ 185 a 700** |
| 2º Sargento | Bling Platina (R$ 450) ou Tiny Domine (~R$ 639); Escala (R$ 449); BI de marketplace (preço não público) | **R$ 450 a 1.100 ou mais** |
| 1º Sargento | Bling Diamante (R$ 650), Tiny Domine (~R$ 639), Omie (R$ 309 ou mais) ou Conta Azul Performance (R$ 799,90); Escala | **R$ 650 a 1.900 ou mais** |
| Tenente, Capitão, Coronel | ERP de médio porte, Nuvemshop Next (sob proposta), BI e OMS | **NÃO VERIFICADO**, provável R$ 2 mil a 15 mil ou mais; confirmar em 3 conversas |

**Regra de bolso para o preço:** o Alfred não pode custar mais do que o ERP que o lojista já paga. Pela seção 2.5 e pela conta de valor da seção 6:

- até ~R$ 150 para o 3º Sargento;
- até ~R$ 300 para o 2º Sargento;
- até ~R$ 500 para o 1º Sargento.

---

## Pergunta 3: plano para atualizar o Alfred (visão do CEO)

O detalhe técnico e o prazo por item são do CTO (`cto_plano_tecnico.md`). A base é `04_plano_ficar_apto.md`: **10 a 12 dias** de 1 pessoa até o piloto controlado e **17 a 21 dias** até estar apto a comercializar.

**Prioridade de negócio dos 7 bloqueantes:**

| Ordem | Bloqueante | Por que nessa ordem (negócio) | Paralelo? | Critério de pronto (negócio) |
|---|---|---|---|---|
| 1 | **G11, lojas reais** | Sem loja real não há prova, preço nem mensagem. É o gargalo comercial número 1 | **Começa hoje, em paralelo a tudo**, e é tarefa do fundador, não do código | 10 lojistas recrutados (3º e 2º Sargentos); histórico de 6 a 12 meses de pelo menos 5, com termo de consentimento e dados anonimizados |
| 2 | **G9, previsão** | É a arma de venda contra o grátis (UpSeller e ML) | depois de ter as lojas (usa o histórico delas) | backtest vence a média móvel em WAPE em pelo menos 3 de 5 lojas reais, e o viés de Black Friday cai abaixo de 10% |
| 3 | **G4, custo de IA** | Sem isso, cada cliente pode dar prejuízo | em paralelo com 1 | custo por mensagem medido com chave de teste (`count_tokens`) e margem do pior caso positiva em todo plano |
| 4 | **G8, LGPD** | Sem isso, o lojista de 2º Sargento para cima (e o contador dele) não assina | em paralelo, sem código | política com controlador, DPO e operadores publicada |
| 5 | **G1, isolamento no banco real** | condição do piloto | em paralelo com 6 | teste de isolamento rodando contra um branch do Supabase |
| 6 | **G2, deploy com rollback** | idem | | deploy de preview com rollback testado |
| 7 | **G3, Stripe real** | só é preciso quando alguém for pagar | último; os pilotos podem pagar por Pix ou link manual | assinatura, cancelamento e falha de pagamento testados no modo teste |

**Observação do CEO:** o piloto pago **não espera o Stripe**. Cobre por Pix e vá para o Stripe quando houver 10 pagantes.

---

## Pergunta 4: robustez do servidor (visão do CEO)

O dimensionamento e os preços de infraestrutura são do CTO. Meu insumo é a **mistura de patentes** e o uso esperado:

| Contas | Mistura (HIPÓTESE) | Picos de uso |
|---|---|---|
| 100 (piloto) | 10% Cabo, 50% 3º Sargento, 25% 2º Sargento, 15% 1º Sargento | segunda de manhã (planejamento de compra) e véspera de datas sazonais |
| 1.000 | 20% Cabo, 45% 3º Sargento, 20% 2º Sargento, 15% 1º Sargento | idem; 10% a 15% das contas simultâneas no pico (HIPÓTESE) |
| 3.000 a 10.000 | entra o plano gratuito (Soldado) se o funil de conteúdo vingar: muitas contas, pouco uso de IA | o pico do grátis não pode derrubar o pago: fila separada |
| 50.000 | só faz sentido com o plano grátis massivo | — |

**Implicação comercial do teste de carga** (p95 de 62,5 s com 10 usuários e 627 s com 100): o lojista não espera um minuto pela lista de compras. A análise tem de ser **assíncrona, com aviso pronto por WhatsApp ou e-mail**. Isso também melhora o produto: "sua lista de compras de segunda chegou".

---

## Pergunta 5: banco de dados mais rápido (visão do CEO)

É do CTO. Do ponto de vista de negócio:

- só otimizar o que o piloto medir como lento;
- nada de réplica de leitura nem particionamento antes de 1.000 contas;
- índice nas consultas reais e pool de conexões em modo transaction primeiro, porque custam pouco.

---

## Pergunta 6: oferta por patente (em profundidade)

### 6.1 Valor que o Alfred gera por patente (HIPÓTESE, com conta)

**Fórmula por mês**, F = faturamento mensal:

- **Capital parado liberado** = estoque × excesso × custo de oportunidade
  = (F × 55% CMV × 3 meses de cobertura) × 20% × 2% ao mês = **0,66% de F**.
- **Ruptura evitada** = F × 5% de venda perdida por ruptura × 50% evitada pelo Alfred × 25% de margem de contribuição = **0,625% de F**.
- **Horas poupadas** = horas por mês em reposição × custo da hora do dono.

**Origem das premissas:**

- 55% de CMV, 3 meses de cobertura, 20% de excesso, 2% ao mês, 5% de ruptura, 50% evitada e 25% de margem são **HIPÓTESE**. São as mesmas de `docs/OFERTAS.md` e `03_unit_economics.md`.
- O financeiro deve trocar CMV e margem pela tabela de margens dele.
- **A redução da ruptura só pode ser prometida depois do G9 e do G11.**

| Patente | F no ponto médio | Capital liberado | Ruptura evitada | Horas (h/mês × R$/h) | **Valor/mês** | 10% a 20% do valor |
|---|---|---|---|---|---|---|
| Soldado | R$ 3,5 mil | R$ 23 | R$ 22 | 2 × 30 = R$ 60 | **~R$ 105** | R$ 11 a 21 |
| Cabo | R$ 15 mil | R$ 99 | R$ 94 | 6 × 35 = R$ 210 | **~R$ 403** | R$ 40 a 81 |
| 3º Sargento | R$ 45 mil | R$ 297 | R$ 281 | 10 × 40 = R$ 400 | **~R$ 978** | **R$ 98 a 196** |
| 2º Sargento | R$ 85 mil | R$ 561 | R$ 531 | 16 × 40 = R$ 640 | **~R$ 1.732** | **R$ 173 a 346** |
| 1º Sargento | R$ 150 mil | R$ 990 | R$ 938 | 24 × 45 = R$ 1.080 | **~R$ 3.008** | **R$ 301 a 602** |
| Tenente | R$ 750 mil | R$ 4.950 | R$ 4.688 | 40 × 50 = R$ 2.000 | ~R$ 11.638 | R$ 1.164 a 2.328 |
| Capitão | R$ 3 mi | R$ 19.800 | R$ 18.750 | 80 × 60 = R$ 4.800 | ~R$ 43.350 | R$ 4.335 a 8.670 |
| Coronel | R$ 10 mi | R$ 66.000 | R$ 62.500 | 160 × 70 = R$ 11.200 | ~R$ 139.700 | R$ 14 mil a 28 mil |

**Comparação com o custo de servir:**

- custo variável atual do Essencial: ~R$ 64 por mês (IA + Stripe + suporte + infraestrutura; `03_unit_economics.md`, após 09/12);
- pior caso com o teto de IA de US$ 0,40 por dia: ~R$ 88.

**Consequência:** Soldado e Cabo não sustentam um plano pago com chat de IA ilimitado. O plano deles tem de ser **sem chat de IA, ou com IA muito racionada**.

### 6.2 Plano e preço por patente

| Patente | Plano proposto | Preço-teste | % do valor | Comparado com o gasto em ferramentas | Escopo | Teto de IA (proposta, o financeiro valida) |
|---|---|---|---|---|---|---|
| Soldado | **Alfred Recruta** (grátis) | R$ 0 | — | — | lista de compras semanal **só com as contas** (sem chat), calculadora de custo de importação, conteúdo que ensina; captura o lead | ~zero (sem chamada de IA, ou 1 resumo por semana) |
| Cabo | **Alfred Cabo** | **R$ 59** (R$ 49 no anual) | ~15% | abaixo do ERP dele (R$ 110 a 280) | Recruta + alerta de ponto de pedido + 1 conversa com IA por dia | US$ 0,10 por dia (~1 mensagem a US$ 0,069); confirmar margem |
| 3º Sargento | **Alfred Essencial** | **R$ 147** (R$ 127 no anual) | 15% | perto do Bling Titânio (R$ 185) | o Essencial atual + previsão com sazonalidade + caixa | US$ 0,40 por dia (já proposto) |
| 2º Sargento | **Alfred Pro Start** | **R$ 297** | 17% | ~1/3 a 2/3 do ERP | Pro até 1.000 SKUs, um canal principal + Full | US$ 0,80 por dia (HIPÓTESE) |
| 1º Sargento | **Alfred Pro** | **R$ 497** | 16,5% | menos que o ERP (R$ 650 ou mais) | Pro atual: multicanal, scorecard de fornecedor, cotação, leitura de ads | US$ 1,50 por dia (já proposto) |
| Lacunas | a do piso (opção A da seção 2.2) | — | — | — | — | — |
| Tenente | **Pilotos de design partner** (só depois de G1, G3, G4 e G8) | R$ 1.500 por mês ou 10% do capital liberado no trimestre, o que for maior | ~13% | — | diagnóstico, backtest e reposição assistida, com o fundador junto | por contrato |
| Capitão e Coronel | **não atender agora** | — | — | — | — | — |

**Mudanças em relação a `docs/OFERTAS.md`:**

- **Essencial de R$ 97 para R$ 147.** Com R$ 97, o LTV/CAC fica em 1,83 e a margem do pior caso em 9%. A conta de valor do 3º Sargento sustenta R$ 147, e o próprio `03_unit_economics.md` já sugeria de R$ 147 a 197.
- **O Pro ganha um degrau de R$ 297** para o 2º Sargento.

**Como testar o preço:** na conversa de validação, mostre o valor em R$ da loja dele (backtest) e ofereça dois preços:

- 3º Sargento: R$ 147 ou R$ 197;
- 1º Sargento: R$ 497 ou 10% do capital liberado.

Conta quem paga o piloto, não quem elogia.

### 6.3 Qual patente atacar primeiro, e por quê

**Recomendação: 3º Sargento + 2º Sargento (R$ 30 mil a R$ 100 mil por mês), somando as lacunas de 20 a 30 e de 60 a 70 mil.**

| Critério (nota de 0 a 10) | Soldado | Cabo | **3º Sargento** | **2º Sargento** | 1º Sargento | Tenente |
|---|---|---|---|---|---|---|
| Dor de estoque (há capital parado e ruptura relevantes) | 2 | 4 | **7** | **8** | 9 | 9 |
| Disposição a pagar (valor em R$ × preço) | 1 | 3 | **7** | **8** | 8 | 9 |
| Tamanho (lojistas, central) | 201 mil | 106 mil | **52 mil (+46 mil da lacuna)** | **14 mil (+8 mil)** | 16 mil | 1,6 mil |
| Acesso (WhatsApp, Instagram, comunidades) | 9 | 9 | **8** | **7** | 6 | 3 |
| Concorrência (o ERP dele já faz bem?) | grátis basta | grátis basta | **ERP de entrada, sugestão por estoque mínimo** | idem | Tiny, Omie ou comprador | ERP grande + BI |
| Exigência sobre o produto (SLA, integração, multiusuário) | baixa | baixa | **média** | **média** | alta | muito alta |
| **Total (das 4 notas)** | 13 | 20 | **29** | **29** | 29 | 24 |

- **Desempate:** o 1º Sargento empata em nota, mas exige integração com ERP e mais SKUs (pressão de infraestrutura), tende a ter comprador ou consultoria e o ciclo de venda é mais longo. Ele fica para a **segunda onda** (meses 3 a 6), com o Pro.
- **Conflito com o posicionamento atual:** o fundador descreve o Alfred como "para e-commerces iniciantes". **Iniciante no conhecimento ≠ pequeno no faturamento.** Muito 3º Sargento cresceu rápido no ML e na Shopee e ainda decide compra no olho: tem caixa, tem dor e é "iniciante" em gestão de compras. Mantenha o tom didático (o Alfred explica e ensina) e mire a régua de faturamento a partir de R$ 30 mil.

### 6.4 Atender Oficiais agora? **Não.** Só Praças, com uma exceção controlada

**Motivos:**

1. **Infraestrutura:** p95 de 62,5 s com 10 usuários numa instância e 627 s com 100. Oficiais têm 1.000 a 5.000 SKUs ou mais e várias pessoas usando ao mesmo tempo.
2. **Integração:** Oficial não sobe planilha. Exige conexão com o ERP (Bling, Tiny, Omie ou ERP de médio porte) e com o WMS. O Alfred não tem nenhuma (G14).
3. **Contrato e risco:** DPA de LGPD, SLA, segurança revisada pela TI do cliente. G8 aberto.
4. **Tributação diferente:** fora do Simples (Lucro Presumido ou Real), com ICMS-ST complexo. A base de conhecimento ainda não foi revisada por contador (`07_nao_verificado.md`).
5. **Tamanho e ciclo:** cerca de 2 mil Oficiais na estimativa central (subestimado, ver 2.3). O ciclo de venda é de meses, o fundador é solo, e um único cliente desses consome o mês.

**Exceção:**

- 1 a 3 **Tenentes como design partners pagos**, **só depois** de G1, G3, G4 e G8.
- O objetivo é case e preço de referência, não receita.
- O fundador opera junto ("serviço com software"). O valor por conta (~R$ 11 mil por mês) justifica cobrar R$ 1.500 ou mais.

### 6.5 Canal de aquisição por patente

| Patente | Canal principal | Isca | CAC-alvo (HIPÓTESE) | Métrica |
|---|---|---|---|---|
| Soldado | conteúdo orgânico do fundador (Reels, TikTok, YouTube: "quanto comprar do seu produto campeão"); parceria com cursos e mentores de ML e Shopee | Alfred Recruta grátis + planilha-modelo | ~R$ 0 a 20 | cadastros por semana; % que chega a R$ 10 mil e vira Cabo |
| Cabo | o mesmo conteúdo + e-mail e WhatsApp do funil do Recruta; contadores de e-commerce (o Cabo "economiza imposto": o contador é a porta) | calculadora de custo de importação | ~R$ 80 a 150 | trial → pago |
| **3º e 2º Sargento** | **prospecção direta (DM no Instagram, LinkedIn, grupos de WhatsApp de sellers)** + **parcerias com mentores de marketplace, agentes de importação e despachantes** + listagem nas lojas de apps (Nuvemshop, Bling) quando houver integração | **diagnóstico grátis de 30 min: "quanto dinheiro está parado no seu estoque"** (backtest com o histórico dele) | ~R$ 300 a 600 | conversas → diagnósticos → pilotos pagos (meta: 3 em 10) |
| 1º Sargento | outbound direto + indicação de consultorias de marketplace e de contadores; webinar com caso real | diagnóstico + piloto de 30 dias a 50% do preço | ~R$ 1.000 a 1.500 | pilotos pagos (meta: 2 em 10) |
| Tenente | relacionamento direto do fundador, eventos (Fórum E-commerce Brasil) | estudo de caso dos Sargentos | alto | 1 a 3 design partners |

### 6.6 Posicionamento contra os ERPs

**Frase:**

> Para o lojista de marketplace que já fatura de R$ 30 mil a R$ 100 mil por mês e ainda decide compra no olho, o **Alfred** é o **comprador de bolso** que diz **o que comprar, quanto e quando, cabendo no seu caixa e no prazo do fornecedor ou da importação**, e mostra em reais quanto você deixa de perder. Diferente da sugestão do ERP, que só olha o estoque mínimo, e do chatbot genérico, que lê seus dados mas não responde pelo resultado.

**Promessa mensurável (só depois do G9 e do G11):** em 90 dias, X% menos dinheiro parado e Y% menos dias de ruptura na curva A, medidos contra o backtest da sua própria loja.

**Objeções e respostas:**

| Objeção | Resposta |
|---|---|
| "O UpSeller ou o ML já sugerem compra de graça." | "Rode os dois na mesma loja: o diagnóstico mostra, no seu histórico, quanto cada sugestão teria deixado parado e quanto teria faltado." **Só vale depois que o G9 vencer a média móvel.** |
| "Eu já pergunto ao Claude dentro do Bling." | "O chat lê seus dados. O Alfred calcula lote, caixa, prazo de importação e custo nacionalizado, guarda as regras da sua loja e diz quando a compra precisa sair." |
| "Mais uma mensalidade." | "Custa menos que o seu ERP, e o diagnóstico mostra o valor em R$ antes de você pagar." |
| "Meus dados vão para a IA?" | política LGPD publicada, modo local para a planilha e nenhum número inventado (o validador barra) |

**Defensabilidade (como não ser só uma feature):**

1. **Integração** com Bling, Tiny e UpSeller via API, saindo da planilha.
2. **Prova em R$** por loja: backtest no onboarding.
3. **Fluxo completo:** sugestão → pedido ao fornecedor → trânsito → recebimento → reposição do Full.
4. **Memória** das regras de cada loja.
5. **Conteúdo e comunidade** próprios dos Sargentos como distribuição.

---

## Riscos principais (máximo de 3)

1. **Comoditização pela IA dentro do ERP:** Bling MCP, Lis, sugestão grátis do UpSeller e do ML. Se o G9 não vencer o baseline nas lojas reais, o Alfred não tem tese. **Mitigação:** G9 com lojas reais antes de qualquer gasto em aquisição.
2. **Mercado estimado, não medido:** toda contagem por patente é HIPÓTESE, e a régua por faixa mais recente é de 2022. **Mitigação:** perguntar o faturamento nas conversas e pedir à Nubimetrics e à Nuvemshop o recorte por faixa.
3. **Fundador solo com duas frentes** (técnica e comercial). **Mitigação:** o que **não fazer agora**: Oficiais, plano gratuito em escala, novas integrações antes de validar o preço.

## Próximos passos (24 a 72 horas)

1. **24 h:** listar 30 lojistas de 3º e 2º Sargento (vendedores MercadoLíder Gold ou Platinum em nichos de revenda e importação, grupos de WhatsApp de sellers) e mandar 10 mensagens com a isca "diagnóstico grátis: quanto dinheiro está parado no seu estoque".
2. **48 h:** fazer 3 conversas com o roteiro de `docs/OFERTAS.md`, acrescentando:
   - "quanto fatura por mês?";
   - "quanto paga hoje de ERP e ferramentas?";
   - "usa a sugestão de compra do UpSeller, do Bling ou do ML? confia nela?".
3. **48 h:** pedir ao responsável pela rede da sessão que libere `bling.com.br`, `upseller.com`, `site.nuvemshop.com.br`, `olist.com` e `omie.com.br` para confirmar os preços nas páginas oficiais e baixar o NuvemCommerce 2026.
4. **72 h:** o fundador decide a régua (opção A, B ou C da seção 2.2) e o preço do Essencial (R$ 97 ou R$ 147). O financeiro roda `unit_economics.py` com R$ 147 e R$ 297 e com o teto de IA do plano Cabo (US$ 0,10 por dia).
5. **72 h:** com 1 a 2 lojas que aceitarem, pedir o histórico de 6 a 12 meses, com consentimento e anonimização, para o primeiro backtest real (G11 + G9).
