# Economia da assinatura

> **Atualização de 09/12/2026 (etapas 2 e 3 do plano comercial).** O prompt da IA agora leva só um
> resumo: 53,7 mil caracteres por chamada, MEDIDOS, constantes de 150 a 3.000 SKUs (antes eram 567 mil
> caracteres com 150 SKUs, crescendo com a loja). Custo por mensagem: **US$ 0,069** (antes US$ 0,357 no
> Essencial e US$ 2,63 no Pro). O teto de IA passou a ser por plano e reservado ANTES da chamada.
> Com os tetos propostos (Essencial US$ 0,40/dia, Pro US$ 1,50/dia):
>
> | Plano | Margem bruta típica | Margem no pior caso (teto todo dia) | LTV/CAC típico | Payback |
> |---|---|---|---|---|
> | Essencial R$ 97 | 34,0% | 9,0% | 1,83 | 9,1 meses |
> | Pro R$ 497 | 66,5% | 33,5% | 6,29 | 4,5 meses |
>
> Ponto de equilíbrio: 12 assinantes Essencial (antes 18). O Essencial continua fraco (LTV/CAC < 3):
> o negócio fecha com o Pro. A conversão de caracteres para tokens (3,5) segue HIPÓTESE até medir com
> `count_tokens` numa chave de teste. As tabelas abaixo são da versão de 07/12; os números atuais
> estão em `03_unit_economics.csv`.

As premissas são editáveis em `unit_economics.py`. Rodar `python avaliacao_comercial/unit_economics.py` regera os dois CSVs:
- `03_unit_economics.csv`: os cenários;
- `03_premissas.csv`: cada premissa com o tipo (DADO ou HIPÓTESE) e a fonte.

## Fontes externas (consultadas em 07/12/2026)

| Item | Valor | Fonte |
|---|---|---|
| Claude Sonnet 5 (modelo padrão, `config_ia.py:16`) | US$ 2 de entrada e US$ 10 de saída por milhão de tokens; janela de 1 milhão | Referência oficial da Anthropic (tabela de 03/11/2026) |
| Vercel Pro | US$ 20 por assento por mês, com US$ 20 de crédito de uso | [vercel.com/pricing](https://vercel.com/pricing) |
| Supabase Pro | a partir de US$ 25 por mês por organização | [supabase.com/pricing](https://supabase.com/pricing) |
| Upstash Redis | US$ 0,20 por 100 mil comandos (pay as you go) | [upstash.com/pricing/redis](https://upstash.com/pricing/redis) |
| Stripe Brasil, cartão nacional | 3,99% + R$ 0,39 | Terceiros: [abacatepay.com/blog/taxas-da-stripe](https://www.abacatepay.com/blog/taxas-da-stripe). **Não confirmei na página oficial**; conferir em stripe.com/br/pricing |

## Custo de IA por mensagem (estimado a partir de prompts medidos)

- **Fórmula:** tokens ≈ (23.761 caracteres fixos + 3.783 × SKUs) ÷ 3,5, com 1,5 chamada por mensagem e 800 tokens de saída.
- **Origem dos números:** caracteres medidos na auditoria; o divisor 3,5 é HIPÓTESE.
- **Nenhuma chamada real foi feita** (sem chave). Antes de cobrar, confirmar com 3 a 5 chamadas reais.

| Loja | Hoje (análise inteira no prompt) | Depois de mandar só um resumo (~25 mil tokens, HIPÓTESE) |
|---|---|---|
| 100 SKUs | US$ 0,36 | US$ 0,09 |
| 500 SKUs | ~US$ 1,64 | US$ 0,09 |
| 800 SKUs | US$ 2,63 | US$ 0,09 |
| mais de ~850 SKUs | não cabe na janela: a IA falha e o Alfred responde só com as contas | US$ 0,09 |

## Margem por plano (R$/mês, câmbio US$ 1 = R$ 5,50, HIPÓTESE)

| Plano | Cenário | IA/mês | Margem bruta | LTV/CAC | Payback |
|---|---|---|---|---|---|
| Essencial R$ 97 (100 SKUs, 5 msgs/dia) | hoje | R$ 216 | **−R$ 141 (−145%)** | negativo | nunca |
| Essencial R$ 97 | hoje, pior caso (teto todo dia) | R$ 330 | **−R$ 255** | negativo | nunca |
| Essencial R$ 97 | depois da correção do prompt | R$ 53 | R$ 22 (23%) | 1,2 | 13,6 meses |
| Essencial R$ 97 | depois da correção, IA em dobro | R$ 105 | −R$ 31 | negativo | nunca |
| Pro R$ 497 (800 SKUs, 10 msgs/dia) | hoje | R$ 242 (limitado pelo teto) | R$ 172 (35%) | 3,3 | 8,7 meses |
| Pro R$ 497 | depois da correção | R$ 105 | **R$ 309 (62%)** | 5,9 | 4,9 meses |
| Pro R$ 497 | depois da correção, pior caso | R$ 330 | R$ 84 (17%) | 1,6 | 17,9 meses |
| Pro R$ 497 | depois da correção, churn em dobro | R$ 105 | R$ 309 | 2,9 | 4,9 meses |
| Pro R$ 497 | depois da correção, CAC em dobro | R$ 105 | R$ 309 | 2,9 | 9,7 meses |

Cada linha desconta também Stripe, suporte (HIPÓTESE: R$ 15 no Essencial, R$ 60 no Pro) e R$ 3 de infraestrutura variável por conta (HIPÓTESE). As premissas do LTV/CAC são todas HIPÓTESE:

| Premissa | Essencial | Pro |
|---|---|---|
| CAC | R$ 300 | R$ 1.500 |
| Churn mensal | 6% | 3,5% |

**Exposição máxima de IA**, se todas as contas baterem o teto de US$ 2 todos os dias (30 dias):

| Contas | Exposição por mês |
|---|---|
| 100 | R$ 33.000 |
| 1.000 | R$ 330.000 |
| 3.000 | R$ 990.000 |

**Custo fixo mensal** (Vercel + Supabase + R$ 150 de ferramentas, HIPÓTESE): cerca de R$ 398. Ponto de equilíbrio: 18 assinantes do Essencial já corrigido, sem pró-labore. Com R$ 8.000 de pró-labore (HIPÓTESE): cerca de 380 assinantes do Essencial ou 27 do Pro.

## Conclusões da lente C (finanças)

1. **Não lançar o Essencial a R$ 97 com o teto de US$ 2/dia.** O pior caso custa 3,4 vezes o preço. O teto tem de ser por plano. Por exemplo, US$ 0,25/dia no Essencial dá cerca de R$ 30/mês (HIPÓTESE a medir).
2. **Corrigir o prompt é pré-requisito financeiro, não só técnico.** Ele reduz o custo por mensagem em cerca de 4 a 30 vezes, conforme o tamanho da loja.
3. Mesmo corrigido, o Essencial a R$ 97 tem LTV/CAC de 1,2. Caminhos: preço de R$ 147 a 197, limite de mensagens, ou CAC muito baixo (conteúdo ou parceria). O Pro é saudável (62%, LTV/CAC 5,9), se as premissas se confirmarem.

## Conta de valor (para basear o preço, todas as premissas são HIPÓTESE)

| Fonte de valor | Conta | Exemplo por mês |
|---|---|---|
| Capital parado liberado | estoque em excesso × custo de oportunidade de 2% ao mês | R$ 60 mil × 2% = **R$ 1.200** (o dado de exemplo do repositório mostra R$ 59.642 em excesso: fictício) |
| Ruptura evitada | dias × unidades/dia × margem/un. | 7 × 5 × R$ 20 = **R$ 700** por SKU A por episódio |
| Horas poupadas | horas/mês × custo da hora | 16 h × R$ 40 = **R$ 640** |

Regra de preço: cobrar de 10% a 20% do valor comprovado no backtest de cada loja. Para testar: em 5 a 10 lojas reais, rodar o backtest com o histórico delas, mostrar o valor em R$ e oferecer 2 faixas de preço. Conta-se quem paga o piloto.
