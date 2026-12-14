# Plano integrado: CTO + CEO + gerente financeiro

Data: 14/12/2026. Consolida os três relatórios desta pasta:
- `cto_plano_tecnico.md` (CTO);
- `ceo_mercado_e_oferta.md` (CEO);
- `financeiro_margens_e_unit_economics.md` e `margens_por_patente.csv` (gerente financeiro).

Ponto de partida: avaliação comercial **INAPTO, 33/100**, com 7 bloqueantes abertos (G1, G2, G3, G4, G8, G9, G11).

**Como ler.** **DADO** é medido ou tem fonte com data. **HIPÓTESE** é premissa a validar. As fontes da web foram lidas por trechos de busca e pela documentação oficial da Vercel e do Supabase (conectores MCP), porque a rede desta sessão bloqueou a maioria dos sites. Cada relatório lista o que ficou **NÃO VERIFICADO**.

---

## Decisão (resumo de 1 minuto)

1. **Público agora: só Praças, com foco em 3º e 2º Sargento** (R$ 30 mil a R$ 100 mil por mês).
   - O tom continua de quem ensina o iniciante. Mas, como diz o CEO, iniciante em gestão de compras não é o mesmo que pequeno em faturamento.
   - Soldado entra grátis, sem chat de IA, como funil.
   - 1º Sargento é a segunda onda, com o Pro.
   - Oficiais ficam de fora, com no máximo 1 a 3 Tenentes como pilotos pagos depois de G1, G3, G4 e G8.
2. **Preço de teste:**

   | Plano | Preço |
   |---|---|
   | Recruta (Soldado) | grátis, sem IA |
   | Cabo | **R$ 59 a R$ 67**, com teto de IA baixo |
   | Essencial (3º Sargento) | **R$ 147** (não R$ 97) |
   | Pro Start (2º Sargento) | **R$ 297** |
   | Pro (1º Sargento) | **R$ 497** |

3. **Ordem técnica: pré-correção → G2 → G1 → G4 → G3 → G9 → G11**, com G8 (LGPD) em paralelo desde o dia 1.
   - São cerca de **14 a 16 dias úteis** de trabalho próprio.
   - O prazo do jurídico e o das lojas reais correm por fora.
4. **Servidor:** a infraestrutura não é o problema de custo; a IA é.
   - Infra sem IA: menos de R$ 3 por conta a partir de 1.000 contas.
   - IA: R$ 35 a R$ 66 por conta.
   - O trabalho que paga a margem é o G4: teto de IA com falha fechada, cache de prompt e Haiku nas perguntas simples.
5. **Banco:** fazer os itens 1 a 5 da tabela da P5 (cerca de 3 dias) antes de 100 contas. O item 1 corrige um bug de dado: pedidos com vários itens perdem linhas.

---

## Respostas às 6 perguntas

### P1. Margem de lucro por patente (financeiro, com o CEO conferindo)

Lucro líquido do **lojista** no ponto médio de cada faixa. As tarifas de marketplace e as alíquotas do Simples são DADO; o mix de canais, o CMV, a mídia e o custo fixo são HIPÓTESE.

| Patente | Faturamento/mês | Regime | Margem bruta | Margem de contribuição | **Margem líquida** |
|---|---|---|---|---|---|
| Soldado | R$ 2–5 mil | Simples 4% (ou MEI) | 51,0% | 19,7% | **11,1%** |
| Cabo | R$ 10–20 mil | Simples 4% | 51,0% | 20,7% | **12,7%** |
| 3º Sargento | R$ 30–60 mil | Simples 6,9% | 48,1% | 16,7% | **6,7%** |
| 2º Sargento | R$ 70–100 mil | Simples 8,5% | 46,5% | 15,9% | **5,9%** |
| 1º Sargento | R$ 100–200 mil | Simples 9,5% | 45,5% | 14,5% | **4,5%** |
| Tenente | R$ 500 mil–1 mi+ | Lucro Presumido | 46,3% | 13,6% | **2,8%** |
| Capitão | R$ 1–5 mi | Lucro Presumido | 48,3% | 17,1% | **7,1%** |
| Coronel | R$ 5–15 mi | Lucro Real | 48,1% | 17,5% | **7,6%** |

Leitura:
- A margem cai do Cabo ao Tenente porque o imposto sobe. Soldado e Cabo parecem mais rentáveis porque o dono não tira pró-labore.
- **O CMV manda em tudo:** cada 5 pontos de CMV mudam a margem líquida em cerca de 5 pontos.
- A saída do Simples (teto de R$ 400 mil por mês) cai **dentro da lacuna de R$ 200 a 500 mil**. O financeiro sugere uma patente de transição ("Subtenente"); a decisão é do fundador.
- Para refazer a conta: `python calculo_margens.py saida.csv`.

### P2. Pesquisa de mercado (CEO)

- E-commerce brasileiro: **R$ 235,5 bi em 2025** e cerca de **R$ 260 bi projetados para 2026** (ABIACOM, via busca). São cerca de 2,1 milhões de lojas virtuais e 627 mil PMEs no Mercado Livre.
- Lojistas por patente (HIPÓTESE, `estimativa_lojistas_por_patente.py`):

  | Patente | Lojistas |
  |---|---|
  | Soldado | 201 mil |
  | Cabo | 106 mil |
  | 3º Sargento | 52 mil (+46 mil na lacuna de 20 a 30 mil) |
  | 2º Sargento | 14 mil |
  | 1º Sargento | 16 mil |
  | Tenente | 1,6 mil |

- Concorrentes e preço mensal (DADO via busca, faixa de planos):

  | Concorrente | Preço |
  |---|---|
  | Bling | R$ 55 a R$ 650, com conector MCP no Claude |
  | Olist/Tiny | R$ 49 a R$ 639, com a assistente Lis |
  | UpSeller | grátis, com sugestão de compra |
  | Omie | a partir de R$ 309 |
  | Conta Azul | R$ 179,90 a R$ 799,90 |
  | Nuvemshop | grátis a R$ 449 |

- **Risco central:** a sugestão de compra e o chat com IA viraram commodity. O Alfred só se defende como dono do fluxo de compra, com prova em R$ por loja (backtest que vença a média móvel).

### P3. Atualizar o Alfred o mais rápido possível (CTO, com prioridades do financeiro)

| Ordem | O quê | Dias | Pronto quando |
|---|---|---|---|
| 0 | Rotas pesadas de `async def` para `def` (hoje o chat fica em fila numa instância); chave `(tenant_id, id_pedido, sku)`; remover `/api/report` | 1 | p95 com 10 usuários ≤ 2× o de 1 usuário; pedido de 3 SKUs grava 3 linhas |
| G2 | Preview na Vercel + branch do Supabase + Upstash e Stripe de teste; rollback testado | 1,5 | rollback executado 1 vez, com tempo medido |
| G1 | Isolamento contra o banco real (47 ataques) | 0,5 | 0 falhas |
| G4 | Teto de IA com falha fechada, cache de prompt, custo real medido | 1 | ≤ US$ 0,07 por mensagem; sem Redis, nenhuma chamada de IA |
| G3 | Cobrança Stripe em modo teste | 1 | inadimplente bloqueado em menos de 1 min; webhook repetido não duplica |
| G8 | LGPD: CNPJ, DPO, DPAs (paralelo) | 1 + jurídico | `/privacidade` sem "pendente" |
| G9 | Previsão escolhe o método pelo menor erro recente por SKU | 4–6 | Alfred ≤ melhor baseline; viés de novembro dentro de ±10% |
| G11 | Backtest em 1 a 3 lojas reais, com autorização e anonimizado | 3 | ao menos 1 loja com ganho sobre a média móvel |

- **Prioridade do financeiro:** o G4 é o único bloqueante que pode gerar prejuízo ilimitado. Ele precisa estar pronto antes de qualquer cobrança real.
- **O que o CEO faz em paralelo:** recrutar lojas para o G11 desde o dia 1, porque esse é o lead time mais longo.
- **O que NÃO fazer agora:** réplica de leitura, particionamento, segundo provedor de IA, voz e Oficiais.

### P4. Robustez do servidor (CTO)

Arquitetura alvo:

| Peça | Configuração |
|---|---|
| API | Vercel Fluid, 2 GB / 1 vCPU, 60 s, chat em streaming |
| Worker de análise | 4 GB / 2 vCPU, 300 s. O pior caso medido é 42 s e 605 MB com 5.000 SKUs |
| Fila | Vercel Queues + tabela `analise_jobs`. Se o Queues (beta) falhar, a saída é polling da tabela |
| Upload | direto para o Storage, sem passar pela função |
| Redis | Upstash, na mesma região |

Custo mensal em USD (câmbio de R$ 5,50 é HIPÓTESE):

| Contas | 100 | 1.000 | 3.000 | 10.000 | 50.000 |
|---|---|---|---|---|---|
| Compute do Supabase | Micro | Small | Medium | Large + réplica | XL + 2 réplicas |
| Infra sem IA | ≈ 46 | ≈ 83 | ≈ 195 | ≈ 615 | ≈ 2.410 |
| Infra por conta (R$) | 2,53 | 0,46 | 0,36 | 0,34 | 0,27 |
| IA base / otimizada | 1.207 / 632 | 12.067 / 6.325 | 36.201 / 18.975 | 120.670 / 63.250 | 603.350 / 316.250 |
| Primeiro gargalo | fila por instância e limite de 4,5 MB | custo e concorrência de IA | cota de tokens por minuto da Anthropic | cota de IA e CPU do banco | contrato de IA, réplica e partição |

A IA é de 70% a 100% do custo variável. Por isso o teto de IA por plano é a variável que mais importa na margem.

### P5. Banco de dados mais rápido (CTO)

Em ordem de ganho por esforço:

1. **Correção de dado:** chave `(tenant_id, id_pedido, sku)`.
2. **Agregar no SQL** (função `metricas_periodo`) em vez de paginar `select *` e somar no pandas. A estimativa é sair de 1–3 s para 20–80 ms (HIPÓTESE, medir).
3. **Reusar o cliente Supabase.**
4. **Índices:** um parcial em `decisoes_compra`, filtro de data no SQL de `chat_logs` e um índice de cobertura em `pedidos_historico`.
5. **Fechamento em lote:** acabar com o N+1 nas decisões.
6. **Cache no Redis** (entre 100 e 1.000 contas): agregados com TTL de 10 min e resumo da análise por hash do arquivo.
7. **Subir o compute** do Supabase por métrica: CPU acima de 70% no pico.
8. **Supavisor em modo transaction** (porta 6543), só se o worker usar `psycopg` direto para `COPY` em massa.
9. **Réplica de leitura**, só a partir de 10.000 contas.
10. **Particionamento anual** de `pedidos_historico`, só com dezenas de milhões de linhas.
11. **RLS como segunda barreira:** usar `app_metadata`, nunca `user_metadata`. Hoje o backend usa `service_role`, então o RLS não custa nada.

Os itens 1 a 5 levam cerca de 3 dias e vão antes de 100 contas. Medir antes e depois com `pg_stat_statements` e `EXPLAIN (ANALYZE, BUFFERS)` na branch.

### P6. Oferta por patente (CEO + financeiro)

| Patente | Valor gerado/mês (HIPÓTESE) | Plano | Preço | Margem do Alfred (Anexo V, típica) |
|---|---|---|---|---|
| Soldado | ~R$ 170 | Recruta: só as contas, sem chat | R$ 0 | custo ~R$ 3 |
| Cabo | ~R$ 380 | Cabo / Essencial Lite: 1 a 2 mensagens por dia, teto de US$ 0,10 a 0,15 por dia | R$ 59–67 | ~35% a R$ 67 |
| 3º Sargento | ~R$ 800 | Essencial | **R$ 147** | ~41% |
| 2º Sargento | ~R$ 1.250 | Pro Start, até 1.000 SKUs | R$ 297 | ~40–55% |
| 1º Sargento | ~R$ 2.100 | Pro | R$ 497 | ~51% |
| Tenente | ~R$ 9.400 | piloto pago de design partner | a partir de R$ 1.500 | por contrato |
| Capitão, Coronel | — | não atender agora | — | — |

- **Ponto de equilíbrio:** 8 assinantes (mix de 70% Essencial e 30% Pro, Anexo V). O custo fixo é de cerca de R$ 700 por mês.
- **Reserva de caixa:** R$ 12 mil a R$ 18 mil para 6 meses, quase todo do CAC dos primeiros pilotos. Cai para cerca de R$ 5 mil se o próprio fundador vender.
- **Payback do mix:** 7,5 meses.

---

## Onde os agentes divergem, e o que decidi

| Tema | CTO | CEO | Financeiro | Decisão |
|---|---|---|---|---|
| Preço do Cabo | — | R$ 59, 1 mensagem por dia | R$ 67, 2 mensagens por dia | **Testar R$ 59 e R$ 67** nas conversas. Com R$ 59, o teto de IA fica em 1 mensagem por dia |
| Essencial | depende de IA ≤ R$ 35 | R$ 147 | R$ 97 a R$ 147, testar R$ 147 | **R$ 147.** A R$ 97, o pior caso dá prejuízo no Anexo V |
| Pro | — | R$ 497 (+ Pro Start R$ 297) | R$ 397 a R$ 497 | **R$ 497**, com degrau de R$ 297 para o 2º Sargento |
| Primeiro alvo | — | 3º e 2º Sargento | do Cabo ao 1º Sargento (o 1º Sargento paga a conta) | **3º e 2º Sargento primeiro**; 1º Sargento nos meses 3 a 6 |
| Infra por conta | < R$ 3 | — | R$ 3 | **< R$ 3.** O `visual/dados/escala.csv` usa R$ 10 e superestima. Corrigir na próxima rodada do gráfico |
| Imposto do Alfred | — | — | Anexo V (15,5%) sem pró-labore | **Levar ao contador.** Com pró-labore de ~R$ 610, o Fator R de 28% leva ao Anexo III (6%) |

**Concordam em:**
- só Praças agora;
- a IA é o custo dominante e precisa de teto com falha fechada;
- G9 e G11 são o caminho crítico do produto: sem provar que o Alfred vence a média móvel em lojas reais, não há tese;
- nada de Oficiais, réplica ou partição antes da hora.

---

## Próximos passos (24 a 72 horas)

**Do fundador (não é código):**
1. Criar uma **chave de teste da Anthropic com limite de gasto** e as **chaves de teste do Stripe**. Cadastrar no ambiente, nunca colar no chat.
2. Liberar um **projeto de preview na Vercel**, uma **branch do Supabase** e um **Upstash de teste** para o G2.
3. **Contador:** CNAE do Alfred, Anexo III ou V, pró-labore e Fator R.
4. **CNPJ e DPO** para o G8.
5. **Listar 30 lojistas** de 3º e 2º Sargento e mandar 10 mensagens com "diagnóstico grátis: quanto dinheiro está parado no seu estoque". Fazer 3 conversas perguntando faturamento, CMV, ferramentas e se confiam na sugestão de compra do ERP.
6. Pedir de 1 a 2 lojas o histórico de 6 a 12 meses, com consentimento, para o primeiro backtest real.

**De código (quando o fundador pedir):**
1. Item 0 do CTO: `def` nas rotas pesadas, chave com SKU e remoção de `/api/report`.
2. Baixar o teto de IA do Essencial para cerca de US$ 0,30 por dia até o preço de R$ 147 ser validado.
3. Rodar de novo o `backtest_previsao.py` depois do commit `7191ff3`.

## Riscos (máximo de 3)

1. **Comoditização:** o Bling MCP, a Lis e o UpSeller dão sugestão de compra com IA. Se o G9 não vencer o baseline em loja real, o Alfred perde a tese.
2. **Custo de IA sem teto efetivo:** se o Redis cair, o teto fura (C9). Prejuízo sem limite até o G4.
3. **Números de mercado estimados:** contagens por patente e preços de concorrentes vêm de trechos de busca. Validar nas conversas com lojistas.
