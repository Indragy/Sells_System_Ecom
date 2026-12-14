# Plano técnico do CTO — Alfred

Data: 14/12/2026. Código lido: commit `6826cb5` (09/12/2026). Autor: CTO (skill `cto-saas-automacoes`).
Foco: perguntas 3, 4 e 5 do `PROMPT.md`. As perguntas 1, 2 e 6 têm resposta curta, do ponto de vista técnico.

## 0. Resumo em 10 linhas

1. **Veredito técnico:** o gargalo não é a infraestrutura. É **(a)** a rota de chat que serializa pedidos e **(b)** o custo de IA. Infra custa centavos por conta; IA custa dezenas de reais por conta.
2. A rota `POST /api/chat` é `async def` e faz pandas e IA de forma síncrona (`src/rotas/chat.py:75`, `:247`). O teste de 09/12 confirma: 10 usuários = 10 × 6,2 s = **p95 62,5 s** (`visual/dados/carga.csv`). Trocar para `def` custa meio dia e é o maior ganho por esforço do projeto.
3. **Bug de dado novo**, achado nesta leitura: a chave de `pedidos_historico` é `(tenant_id, id_pedido)` (`supabase/migrations/20261103110000_tabelas_base.sql:31`), mas o ingest aceita pedido com vários SKUs (`src/ingest.py:1030`). Pedido com mais de 1 item perde linhas ou derruba o upsert, e a falha só vai para o log (`src/rotas/chat.py:206-212`). **Corrigir antes do 1º cliente.**
4. **Ordem dos 7 bloqueantes:** G2 → G1 → G4 → G3, depois G9 → G11. G8 e o recrutamento de lojas correm em paralelo desde o dia 1. São **14 a 16 dias úteis** de 1 pessoa, com caminho crítico G9 → G11.
5. **Fila:** Vercel Queues (tem SDK Python, push mode, US$ 0,60 por 1 milhão de operações) com uma tabela `analise_jobs` no Supabase como fonte da verdade. Vercel Workflows não, por custo de eventos e por ser TypeScript-first.
6. **Infra mensal, sem IA (HIPÓTESE de uso, preços DADO):** cerca de US$ 46 (100 contas), US$ 83 (1.000), US$ 195 (3.000), US$ 615 (10.000) e US$ 2,4 mil (50.000). Isso dá ~R$ 0,25 a 2,50 por conta, contra os R$ 10 por conta supostos em `visual/dados/escala.csv`.
7. **IA mensal (HIPÓTESE, US$ 0,069 por mensagem):** US$ 1,2 mil (100), 12 mil (1.000), 36 mil (3.000), 121 mil (10.000) e 603 mil (50.000). Com cache de prompt e Haiku 5.5 nas mensagens simples, cai para cerca da metade. A cota de tokens por minuto da Anthropic passa a ser gargalo perto de 3.000 a 10.000 contas.
8. **Banco, em ordem de ganho por esforço:** corrigir a chave; agregar no SQL em vez de baixar o histórico inteiro (`src/historico.py:500-547`); reusar o cliente (`:427-434`); índice parcial em `decisoes_compra`; cache no Redis. Supavisor, réplica e particionamento só depois de 3.000 a 10.000 contas.
9. **Atender só Praças agora.** Oficiais (3.000 a 5.000+ SKUs, multi-CNPJ) estouram a resposta de 4,5 MB, o tempo e o custo de IA da arquitetura atual.
10. **Fontes:** páginas da Vercel, Supabase, Upstash e Anthropic, consultadas em 14/12/2026 (seção 1). **vercel.com e supabase.com não abriram por WebFetch neste ambiente.** Os números vêm de trechos dessas páginas no buscador, da documentação oficial lida pelos conectores da Vercel e da Supabase e da referência da Anthropic em cache de 03/11/2026.

---

## 1. Fontes, convenções e o que não verifiquei

**Convenção:** **DADO** é número publicado ou medido, com fonte. **HIPÓTESE** é premissa minha, com o método. **NÃO VERIFICADO** é o que não consegui confirmar, com o modo de verificar.

**Limitação desta sessão:** o WebFetch não resolve `vercel.com` nem `supabase.com` (rede do ambiente). Para ler as páginas inteiras, libere esses domínios. Fiz a pesquisa por três outros caminhos:
- **WebSearch:** trechos das páginas oficiais.
- **Conectores de documentação:** o da Vercel (`search_vercel_documentation`, índice Context7) e o da Supabase (`search_docs`, documentação oficial).
- **Skill `claude-api`:** tabela de preços da Anthropic em cache de 03/11/2026.

### 1.1 Preços e limites (consulta em 14/12/2026)

| # | Item | Valor | Tipo | Fonte |
|---|---|---|---|---|
| V1 | Vercel Pro, Active CPU (Fluid) | a partir de US$ 0,128/h | DADO | [vercel.com/pricing](https://vercel.com/pricing) e [docs/fluid-compute/pricing](https://vercel.com/docs/fluid-compute/pricing), via buscador, 14/12/2026 |
| V2 | Vercel Pro, memória provisionada | a partir de US$ 0,0106/GB-h | DADO | idem |
| V3 | Vercel Pro, invocações | a partir de US$ 0,60 por 1 milhão | DADO | idem |
| V4 | Vercel Pro: CPU, memória e invocações sem franquia; o crédito mensal abate | — | DADO | [vercel.com/docs/functions/usage-and-pricing](https://vercel.com/docs/functions/usage-and-pricing.md), via buscador, 14/12/2026 |
| V5 | Preço regional (Dublin) | US$ 0,168/h CPU; US$ 0,0139/GB-h | DADO | [vercel.com/docs/pricing/regional-pricing/dub1](https://vercel.com/docs/pricing/regional-pricing/dub1), 14/12/2026. **São Paulo (gru1): NÃO VERIFICADO** |
| V6 | Vercel Pro, assento | US$ 20/mês com US$ 20 de crédito de uso | DADO (07/12) | `03_premissas.csv` (vercel.com/pricing, 07/12/2026); não reconfirmado hoje |
| V7 | Tempo máximo (Fluid) | padrão 300 s; máximo 800 s no Pro; até 1.800 s em beta (Node e Python) | DADO | [changelog: higher defaults](https://vercel.com/changelog/higher-defaults-and-limits-for-vercel-functions-running-fluid-compute) e [changelog: 30 minutes](https://vercel.com/changelog/vercel-functions-can-now-run-up-to-30-minutes), 14/12/2026 |
| V8 | CPU e memória por função | Standard: 2 GB / 1 vCPU (padrão). Performance: 4 GB / 2 vCPU (Pro). Com Fluid, a memória se ajusta no painel | DADO | [vercel.com/docs/functions/configuring-functions/memory](https://vercel.com/docs/functions/configuring-functions/memory), 14/12/2026; [vercel.json docs](https://vercel.com/docs/project-configuration/vercel-json) via conector |
| V9 | Corpo de requisição e de resposta | 4,5 MB (413 ou `FUNCTION_RESPONSE_PAYLOAD_TOO_LARGE`). Resposta em streaming não tem esse limite. Requisição de até 20 MiB em beta, com `VERCEL_SUPPORT_LARGE_REQUEST_BODY=1` | DADO | [docs/functions/limitations](https://vercel.com/docs/functions/limitations), [changelog 20 MiB](https://vercel.com/changelog/vercel-functions-now-support-request-bodies-up-to-20mib), [guia Blob](https://vercel.com/kb/guide/how-to-bypass-vercel-body-size-limit-serverless-functions), 14/12/2026 |
| V10 | Vercel Queues (beta) | US$ 0,60 por 1 milhão de operações; mensagem medida em blocos de 4 KiB; a função consumidora é cobrada como função | DADO | [vercel.com/docs/queues/pricing](https://vercel.com/docs/queues/pricing), via buscador, 14/12/2026. Franquia no Pro: **fontes divergem** (1 milhão/mês contra "por uso") |
| V11 | Vercel Queues: SDK Python | `vercel.queue.send(...)` com `retention`, `delay`, `idempotency_key`; `poll_and_handle`; visibilidade padrão de 300 s | DADO | [vercel.com/docs/queues/python-sdk](https://vercel.com/docs/queues/python-sdk), via conector, 14/12/2026 |
| V12 | Vercel Workflows | desde 21/04/2026: eventos a US$ 20 por 1 milhão; dados gravados a US$ 0,50/GB; retidos a US$ 0,50/GB-mês; 10.000 passos por execução | DADO | [vercel.com/docs/workflows/pricing](https://vercel.com/docs/workflows/pricing) e [pricingsaas, 2026W17](https://pricingsaas.com/companies/vercel/diffs/2026W17), 14/12/2026 |
| S1 | Supabase Pro | US$ 25/mês por organização; US$ 10 de crédito de compute (cobre 1 Micro); 8 GB de disco; 250 GB de egress; 100 mil MAU | DADO | [supabase.com/pricing](https://supabase.com/pricing.md) via buscador; [manage-your-usage/compute](https://supabase.com/docs/guides/platform/manage-your-usage/compute) via conector, 14/12/2026 |
| S2 | Excedentes Supabase | disco US$ 0,125/GB; egress US$ 0,09/GB; MAU US$ 0,00325 | DADO | idem; [compute-and-disk](https://supabase.com/docs/guides/platform/compute-and-disk) |
| S3 | Compute Supabase | Micro US$ 10 (1 GB, 60 conexões, 200 clientes de pool); Small US$ 15 (2 GB, 90, 400); Medium US$ 60 (4 GB, 120, 600); Large US$ 110–111 (8 GB, 2 núcleos dedicados, 160, 800); XL US$ 210 (16 GB, 4 núcleos, 240, 1.000); 2XL US$ 410 (380, 1.500); 4XL US$ 960 (480, 3.000) | DADO | [supabase.com/docs/guides/platform/compute-and-disk](https://supabase.com/docs/guides/platform/compute-and-disk), via conector, 14/12/2026 |
| S4 | Troca de compute | geralmente menos de 2 min fora do ar | DADO | idem |
| S5 | Réplica de leitura | mesmo compute do primário, cobrado por hora; disco 1,25× o do primário; fora do crédito de compute e do teto de gasto | DADO | [manage-your-usage/read-replicas](https://supabase.com/docs/guides/platform/manage-your-usage/read-replicas), via conector, 14/12/2026 |
| S6 | Supavisor | transaction mode na porta 6543 para serverless, sem prepared statements; pooler dedicado (PgBouncer) nos planos pagos; pool de até 40% das conexões se usar muito PostgREST, ou 80% se não | DADO | [connecting-to-postgres](https://supabase.com/docs/guides/database/connecting-to-postgres) e [connection-management](https://supabase.com/docs/guides/database/connection-management), via conector, 14/12/2026 |
| S7 | Custo do RLS (benchmarks oficiais) | índice na coluna da política: 171 → <0,1 ms; `(select auth.uid())`: 179 → 9 ms; filtro explícito: 171 → 9 ms | DADO | [row-level-security](https://supabase.com/docs/guides/database/postgres/row-level-security), via conector, 14/12/2026 |
| U1 | Upstash Redis, pay as you go | US$ 0,20 por 100 mil comandos; 1 GB grátis e depois US$ 0,25/GB; 200 GB de banda grátis e depois US$ 0,03/GB | DADO | [upstash.com/pricing/redis](https://upstash.com/pricing/redis), via buscador, 14/12/2026 |
| U2 | Upstash, plano fixo de 250 MB | US$ 10/mês, sem cobrança por comando, 50 GB de banda | DADO | idem. Planos fixos maiores: **NÃO VERIFICADO** |
| A1 | Anthropic, Claude Sonnet 5 | US$ 2 de entrada / US$ 10 de saída por milhão de tokens; janela de 1 milhão | DADO | skill `claude-api` (cache de 03/11/2026, preços oficiais); [platform.claude.com/docs/en/about-claude/pricing](https://platform.claude.com/docs/en/about-claude/pricing) via buscador, 14/12/2026 |
| A2 | Claude Sonnet 5.5 | US$ 2 / US$ 10; leitura de cache a US$ 0,10 | DADO | skill `claude-api` (03/11/2026) |
| A3 | Claude Haiku 5.5 | US$ 0,10 / US$ 0,50 até 100 mil tokens de prompt | DADO | idem |
| A4 | Claude Opus 5.5 | US$ 4 / US$ 20; leitura de cache a US$ 0,20 | DADO | idem |
| A5 | Cache de prompt | escrita: 1,25× (5 min) ou 2× (1 h); leitura: ~0,1× (0,05× no Sonnet 5.5); leitura de cache não conta no limite de tokens de entrada por minuto (ITPM) na maioria dos modelos | DADO | skill `claude-api`, `shared/prompt-caching.md` (03/11/2026) |
| A6 | Batch | ~50% do preço padrão | DADO | skill `claude-api`; [docs pricing](https://docs.anthropic.com/en/docs/about-claude/pricing), 14/12/2026 |
| A7 | Limites de taxa por tier (RPM, ITPM, OTPM) do Sonnet 5 | — | **NÃO VERIFICADO** | O buscador só trouxe tabelas antigas, sem rótulo de tier (Sonnet 4: 50 RPM / 30 mil ITPM / 8 mil OTPM até 4.000 RPM / 2 milhões ITPM / 400 mil OTPM — [docs.anthropic.com/en/api/rate-limits](https://docs.anthropic.com/en/api/rate-limits)). Cada modelo novo tem o próprio balde. **Verificar** na página Limits do Console da conta |

### 1.2 Medições locais usadas no dimensionamento (DADO)

| Medida | Valor | Fonte |
|---|---|---|
| 1 processo, IA simulada em 6 s: 1 / 10 / 25 / 100 usuários | p95 6,4 / 62,5 / 156 / 627 s; CPU máxima 60–66%; memória 163–187 MB | `avaliacao_comercial/visual/dados/carga.csv` (09/12/2026) |
| 4 processos: 25 / 50 / 100 usuários | p95 87 / 155 / 316 s | idem (06/12/2026) |
| 1 análise: 18 / 500 / 3.000 / 5.000 SKUs | 6,2 / 9,6 / 23,6 / 41,7 s; 163 / 215 / 342 / 605 MB; resposta de 58 KB / 1,8 MB / 11,0 MB / 17,8 MB | `auditoria_100usuarios/RELATORIO.md` §3 |
| Prompt depois da correção | 53,7 mil caracteres, constantes de 150 a 3.000 SKUs (cerca de 19 mil tokens, HIPÓTESE de 3,5 caracteres por token) | `03_premissas.csv`, `tokens_entrada_pos_correcao` |

**Leitura:** a latência cresce **linearmente** com os usuários simultâneos (6,2 s × N) e a CPU não passa de 66%. O processo atende **um pedido por vez**. Não falta máquina: falta concorrência no código.

### 1.3 Segredos

Procurei padrões de chave da Anthropic, do Stripe, JWT e do Upstash fora de `.git` e `node_modules`. O único acerto foi `alfred-mcp/package-lock.json`, e são hashes de integridade de pacotes, **não segredos**. Nenhum segredo encontrado.

---

## 2. Diagnóstico do código (o que mudou desde 07/12 e o que falta)

| # | Achado | Arquivo:linha | Status | Impacto |
|---|---|---|---|---|
| C1 | Chat `async def` com pandas e IA síncronos: bloqueia o loop e atende 1 pedido por vez por instância. Na Fluid compute, que põe vários pedidos na mesma instância, isso piora | `src/rotas/chat.py:75` (`async def chat`), `:158-186` (carregar e analisar), `:247` (`gerar_resposta_chat`) | **ABERTO** (carga de 09/12 confirma) | BLOQUEANTE para qualquer concorrência |
| C2 | Mesmo padrão no backtest e na exportação | `src/rotas/analises.py:55`, `:134`, `:223` (`async def`) | ABERTO | ALTA |
| C3 | Chave `(tenant_id, id_pedido)` × pedido com vários SKUs. O ingest declara "id_pedido com SKUs diferentes é um pedido com vários itens — normal" | migração `20261103110000_tabelas_base.sql:31`; `20261103120000_...sql:74`; `src/ingest.py:1027-1030`; upsert em `src/historico.py:480` | **NOVO, ABERTO.** HIPÓTESE forte pela leitura; confirmar com 1 teste na branch | Perda de dado. No lote, o Postgres recusa `ON CONFLICT DO UPDATE` duas vezes na mesma linha, e o erro só vai para o log (`chat.py:206-212`) |
| C4 | Histórico baixado inteiro para o Python a cada consulta, paginado por `range` **sem `ORDER BY`**: páginas não determinísticas, com risco de linha repetida ou perdida | `src/historico.py:500-547`; chamadas em `src/rotas/historico.py:63`, `:107` e `src/rotas/chat.py:294` | ABERTO | Lentidão linear com o histórico e risco de número errado |
| C5 | Um cliente Supabase novo a cada chamada | `src/historico.py:427-434` | ABERTO | Latência a cada pedido |
| C6 | `chat_logs` filtrado por data no Python | `src/chat_logs.py:76-90` | ABERTO | Baixo hoje, cresce com o uso |
| C7 | Fechamento de decisões com 1 UPDATE por decisão (N+1) | `src/decisoes.py:256-258` | ABERTO | Médio |
| C8 | Cota de IA reservada antes da chamada, com teto por plano e teto global | `src/cota_ia.py:109-125`; `chat.py:242-282` | **CORRIGIDO no código** (commit `b499c70`, 09/12). Falta prova com Redis real | — |
| C9 | Sem Redis, cota e limite caem para a **memória de cada instância** (falha aberta) | `src/cota_ia.py:91-106`; `src/protecao.py` | ABERTO | Teto de IA furável em produção se o Upstash cair |
| C10 | `/api/report` legado: agora com teto, mas sempre lê os dados de exemplo `data/*.csv` | `src/rotas/analises.py:319-345` | Corrigido em parte | Remover a rota (superfície inútil) |
| C11 | IA recebe só o resumo (cerca de 19 mil tokens, constante) | commit `90280b2`; `03_premissas.csv` | **CORRIGIDO** (09/12) | — |
| C12 | `maxDuration: 60` para tudo, numa função só | `vercel.json:4-6` | ABERTO | Análise de loja grande não cabe; sem fila |
| C13 | Backend usa `service_role` (ignora o RLS); o isolamento depende do filtro no código | `src/historico.py:429`; migrações com RLS sem policy (`20261103120000_...sql:88-95`) | Por desenho | Ver 5.3 |

---

## 3. Pergunta 3: plano para atualizar o Alfred o mais rápido possível

Premissas: 1 pessoa com Claude Code, em dias úteis (HIPÓTESE). G8 depende de jurídico externo e G11 depende de lojas reais, então os dois começam no dia 1, em paralelo.

### 3.1 Ordem de ataque dos 7 bloqueantes

A regra é proteger primeiro dinheiro e dado, e depois a confiança. G2 vem primeiro porque é a bancada onde se prova G1, G3 e G4.

| Ordem | Portão | O que fazer | Esforço | Depende de | Critério de pronto (objetivo) |
|---|---|---|---|---|---|
| 0 | (pré) C1 + C3 + C10 | Rotas pesadas de `async def` para `def` (o FastAPI roda em threads) ou `run_in_threadpool`. Chave `(tenant_id, id_pedido, sku)` com migração. Remover `/api/report` | 1 d | — | `carga.py --usuarios 10` com 1 processo: p95 ≤ 2× a latência de 1 pedido (hoje 10×). Teste com pedido de 3 SKUs grava 3 linhas. 733 testes verdes |
| 1 | **G2** deploy com rollback | Projeto de preview na Vercel (Fluid ligado, região `gru1` a confirmar), branch do Supabase, Upstash de teste, Stripe em modo teste. Rollback = promover o deploy anterior | 1,5 d | 0 | URL de preview anotada; login → upload → resposta → webhook de teste; **rollback executado 1 vez** com tempo medido; `/api/health` checando banco e Redis em verde |
| 2 | **G1** isolamento no banco real | `eval/fase2/isolamento_supabase.py --confirmo-branch <ref>` contra a branch; repetir os 47 ataques de `auditoria_100usuarios/test_ataques.py` contra o preview | 0,5 d | G2 | Relatório com **0 falhas**; `anon` e `authenticated` negados nas 7 tabelas via PostgREST real |
| 3 | **G4** custo de IA | Provar C8 com Redis real; **falha fechada** em C9 (sem Redis, sem IA: resposta só com as contas); 3 a 5 chamadas reais com chave de teste limitada; ligar cache de prompt no prefixo estável (sistema + ferramentas + resumo) | 1 d | G2, chave de teste | 20 pedidos simultâneos da mesma conta: gasto ≤ teto. Redis derrubado: 0 chamadas de IA. Custo real por mensagem registrado (`uso_ia`) e ≤ US$ 0,07. `cache_read_input_tokens` > 0 da 2ª mensagem em diante |
| 4 | **G3** cobrança | Stripe em modo teste: teste grátis, upgrade, cancelamento, cartão recusado, webhook reenviado | 1 d | G2 | Roteiro com IDs de evento; inadimplência bloqueia acesso em menos de 1 min; webhook repetido não duplica |
| 5 | **G8** LGPD (paralelo, desde o dia 1) | Preencher `ALFRED_EMPRESA_*` e `ALFRED_DPO_*`; listar operadores (Vercel, Supabase, Stripe, Anthropic, Upstash) e transferência internacional; aceitar os DPAs | 1 d próprio + jurídico | CNPJ e DPO definidos pelo fundador | `/privacidade` sem "pendente"; DPAs arquivados em `docs/` |
| 6 | **G9** previsão | Seleção de método por SKU pelo menor erro recente (Alfred, média móvel 28 d ou ano anterior), método mostrado ao usuário; rodar `backtest_previsao.py` de novo depois de `7191ff3` (o CSV ainda é de 07/12) | 4–6 d | — (pode correr em paralelo a 1–4 se houver tempo) | Alfred ≤ melhor baseline em estável e sazonal; viés de novembro dentro de ±10%; aviso de limitação na tela |
| 7 | **G11** lojas reais | Backtest em 1 a 3 lojas com autorização, em modo local e anonimizado | 1 d por loja (3 d) | G9 e dados das lojas (CEO recruta desde o dia 1) | Relatório por loja: ruptura e excesso em R$, com premissas; ao menos 1 loja com ganho do Alfred sobre o ERP ou a média móvel |

**Total:** cerca de **14 a 16 dias úteis** de trabalho próprio (0 + G2 a G4 + G8 próprio = 6 d; G9 = 4–6 d; G11 = 3 d; mais folga). O tempo do jurídico e das lojas fica de fora.

**Caminho crítico:** 0 → G2 → (G1, G4, G3) → G9 → G11. G8 e o recrutamento de lojas não podem esperar: são lead time externo.

### 3.2 O que roda em paralelo

- **Trilho A (código, você):** 0 → G2 → G1 → G4 → G3 → G9 → G11.
- **Trilho B (fundador/CEO, sem código):** CNPJ, DPO, jurídico (G8); recrutar 3 lojas com 6–12 meses de exportação (G11); chave de teste da Anthropic com limite de gasto; chaves de teste do Stripe.
- **Trilho C (depois do piloto, antes de 10 contas):** fila assíncrona e upload por Storage/Blob (G5). Ver 4.3.

### 3.3 O que NÃO fazer agora

Réplica de leitura, particionamento, segundo provedor de IA, voz, Oficiais. Nada disso destrava portão.

---

## 4. Pergunta 4: robustez do servidor

### 4.1 Mistura de patentes e carga assumidas (HIPÓTESE, com método)

| Patente | % das contas | SKUs típicos | Pedidos/mês (faturamento médio ÷ ticket de R$ 90) | CPU por análise (das medidas da seção 1.2) |
|---|---|---|---|---|
| Soldado (R$ 2–5 mil) | 35% | 30 | 39 | ~0,5 s |
| Cabo (R$ 10–20 mil) | 30% | 80 | 167 | ~0,5 s |
| 3º Sargento (R$ 30–60 mil) | 18% | 250 | 500 | ~2 s |
| 2º Sargento (R$ 70–100 mil) | 9% | 600 | 944 | ~4 s |
| 1º Sargento (R$ 100–200 mil) | 6% | 1.200 | 1.667 | ~8 s |
| Oficiais (R$ 500 mil+) | 2% | 3.000–5.000 | 8.333+ | 18–36 s, 342–605 MB |

O ticket de R$ 90 e a divisão percentual são HIPÓTESE. Ajustar com os números do CEO e do financeiro.

**Uso (HIPÓTESE, de `custo_ia.csv`):**
- 6,5 mensagens por conta por dia útil (70% Essencial com 5, 30% Pro com 10), 22 dias por mês, ou seja, 143 mensagens por conta por mês;
- 1 análise com upload por conta por dia útil (22 por mês);
- ~1.100 outros pedidos leves por conta por mês (páginas, dashboard).

**Pico:** janela de 10 h, fator de pico 2,5 para mensagens e 3 para análises (segunda de manhã). Na Black Friday, multiplicar por 3.

**Duração:**
- mensagem: 15 s de parede (1,5 chamada × ~10 s de IA real, HIPÓTESE, **medir no G4**) e 0,5 s de CPU;
- análise: 2 s de CPU em média e 17 s de parede.

**Concorrência pela lei de Little:** simultâneos = taxa × duração.

### 4.2 Capacidade necessária por escala

| Contas | Mensagens/min no pico | Mensagens simultâneas (Black Friday ×3) | Análises simultâneas (×3) | Chamadas de IA/min (RPM) | Tokens de entrada/min no pico, sem / com cache | Tokens de saída/min | Banco: linhas novas/ano (≈ GB) |
|---|---|---|---|---|---|---|---|
| 100 | 2,7 | 0,7 (2) | 0,1 (0,4) | 4 | 77 mil / 32 mil | 3 mil | 0,8 mi (0,3 GB) |
| 1.000 | 27 | 7 (20) | 1,3 (4) | 40 | 770 mil / 324 mil | 32 mil | 8 mi (2,8 GB) |
| 3.000 | 81 | 20 (61) | 4 (11) | 122 | 2,3 mi / 972 mil | 97 mil | 24 mi (8,4 GB) |
| 10.000 | 270 | 68 (202) | 13 (38) | 405 | 7,7 mi / 3,2 mi | 324 mil | 80 mi (28 GB) |
| 50.000 | 1.350 | 338 (1.012) | 63 (188) | 2.025 | 38 mi / 16 mi | 1,6 mi | 400 mi (140 GB) |

Método das colunas de tokens:
- "Sem cache": 19 mil tokens de entrada por chamada (03_premissas.csv).
- "Com cache": cerca de 8 mil tokens não cacheados em média (HIPÓTESE: ~15 mil dos 19 mil são prefixo estável — sistema, ferramentas e resumo da análise — com 60% de acerto). A leitura de cache não conta no ITPM (DADO A5).

Método do banco: cerca de 660 linhas por conta por mês (505 pedidos × 1,3 item, HIPÓTESE) e ~350 bytes por linha com índice (HIPÓTESE).

**Primeiro gargalo em cada degrau (minha leitura):**

| Contas | Gargalo | Por quê |
|---|---|---|
| 100 | C1 (fila por instância) e o limite de 4,5 MB | As lojas de 500+ SKUs devolvem 1,8 MB ou mais |
| 1.000 | Concorrência de IA por conta e custo de IA | Infra sobra |
| 3.000 | Cota de tokens por minuto da Anthropic (~1–2,3 milhões de ITPM) | Precisa de tier alto. NÃO VERIFICADO quanto o tier da conta permite (A7) |
| 10.000 | ITPM (3–8 milhões) e conexões ou CPU do banco nos agregados | Precisa de limite sob contrato ou de um segundo caminho (Claude via Bedrock/Vertex/Foundry, mesma família de modelos) |
| 50.000 | Custo e contrato de IA; o banco pede réplica e partição | — |

### 4.3 Arquitetura alvo (o que muda no código)

1. **API web** (`api/index.py`, função atual): Standard 2 GB / 1 vCPU (V8), `maxDuration` de 60 s. Rotas pesadas como `def`. Chat **com resposta em streaming** (V9: streaming não tem o limite de 4,5 MB e mostra texto logo).
2. **Upload:**
   - o navegador envia direto para o Supabase Storage (URL assinada, mesmo fornecedor que já guarda os dados, sem novo DPA) ou para o Vercel Blob (client upload, V9);
   - a função recebe só o caminho do arquivo.
   - Não depender do corpo de 20 MiB em beta.
3. **Fila: Vercel Queues + tabela `analise_jobs` no Supabase.**
   - `POST /api/analises` grava o job (`pendente`) e faz `send("analises", {job_id}, idempotency_key=job_id)` (V11). A mensagem cabe em 1 bloco de 4 KiB.
   - A função consumidora `api/worker_analise.py` usa **Performance 4 GB / 2 vCPU** e `maxDuration` de **300 s**. O pior caso medido é 42 s e 605 MB com 5.000 SKUs, então 300 s e 4 GB dão 7× de folga.
   - O worker grava o resultado completo no Storage, o resumo na tabela, e marca `pronto`.
   - O navegador consulta `GET /api/analises/{id}` a cada 2 s. Realtime fica para depois.
   - **Concorrência:** 1 job por conta de cada vez, com trava na tabela. Teto global de workers: 2 / 5 / 15 / 40 / 200 nos 5 degraus (≈ o pico ×3 da tabela 4.2).
   - Por que **não Vercel Workflows:** o SDK é voltado a TypeScript (suporte a Python: NÃO VERIFICADO); cobra por evento (US$ 20 por milhão, V12); o Alfred tem 1 passo, não um fluxo de vários.
   - **Plano de saída:** a tabela `analise_jobs` é a fonte da verdade. Se o Queues (beta) falhar ou mudar de preço, o mesmo worker roda por polling da tabela (`select ... for update skip locked`) chamado por um Cron. A troca leva cerca de 1 dia.
4. **IA:**
   - cliente assíncrono ou thread;
   - `cache_control` no prefixo estável;
   - roteamento: Haiku 5.5 para mensagens de classificação e perguntas simples, Sonnet 5/5.5 para o plano;
   - relatório semanal pela Batch API (−50%, A6);
   - teto por conta e teto global já existem (C8), mas com falha fechada (C9).
5. **Redis (Upstash):** limite por IP e por conta, cota de IA, cache de agregados (5.5), sempre na mesma região das funções.

### 4.4 CPU, memória e tempo por função

| Função | CPU / memória | Tempo máx. | Concorrência | Observação |
|---|---|---|---|---|
| `api/index.py` (páginas, chat, histórico) | Standard 2 GB / 1 vCPU | 60 s | Fluid, várias por instância **depois do C1** | Chat em streaming |
| `api/worker_analise.py` (consumidor da fila) | Performance 4 GB / 2 vCPU | 300 s | 1 por conta; teto global por degrau | Loja de 5.000 SKUs: 42 s e 605 MB medidos |
| Webhook do Stripe | Standard | 30 s | — | Já idempotente |
| Cron (fechamento de decisões, relatório semanal em Batch) | Standard | 300 s | 1 | Hoje não existe |

### 4.5 Preço mensal real por degrau (USD; câmbio de R$ 5,50 é HIPÓTESE)

Método: preços DADO da seção 1.1 × uso HIPÓTESE da 4.1. Por conta e por mês: 225 s de CPU ativa, 1,52 GB-h de memória (conservador: cobra a memória durante a espera pela IA) e 1.265 invocações. Comandos de Redis: cerca de 10 por mensagem (limite + reserva + ajuste da cota), 2 por pedido leve, ~4 mil por conta.

| Item | 100 | 1.000 | 3.000 | 10.000 | 50.000 |
|---|---|---|---|---|---|
| Vercel Pro (assentos) | 20 (1) | 20 (1) | 20 (1) | 40 (2) | 60 (3) |
| Vercel CPU + memória + invocações | 2,5 (coberto pelo crédito de US$ 20) | 25 | 75 | 249 | 1.244 |
| Vercel Queues | ~0 | 0,04 | 0,12 | 0,40 | 2 |
| Supabase Pro + compute − US$ 10 de crédito | 25 (Micro) | 30 (Small) | 75 (Medium) | 126 (Large) | 225 (XL) |
| Supabase réplica de leitura | — | — | — | 111 (Large) + disco ~4 | 420 (2× XL) + disco ~44 |
| Supabase disco acima de 8 GB | 0 | 0 | ~1 | ~3 | ~17 |
| Upstash Redis (pay as you go) | 1 | 8 | 24 | 80 (*) | 400 (*) |
| **Infra sem IA** | **≈ 46** | **≈ 83** | **≈ 195** | **≈ 615** | **≈ 2.410** |
| Infra por conta (R$) | 2,53 | 0,46 | 0,36 | 0,34 | 0,27 |
| IA, base (US$ 0,069/mensagem + US$ 0,10/análise) | 1.207 | 12.067 | 36.201 | 120.670 | 603.350 |
| IA, otimizada (cache + Haiku; US$ 0,035 + US$ 0,06) | 632 | 6.325 | 18.975 | 63.250 | 316.250 |
| IA por conta, base / otimizada (R$) | 66 / 35 | 66 / 35 | 66 / 35 | 66 / 35 | 66 / 35 |

(*) Acima de ~10 milhões de comandos por mês, o plano fixo do Upstash tende a sair mais barato. Preço dos planos fixos maiores: NÃO VERIFICADO.

**Fora da conta:**
- Vercel Blob ou Supabase Storage dos uploads e transferência de dados (preço não verificado nesta sessão);
- Sentry pago;
- add-on de PITR/backup do Supabase (NÃO VERIFICADO);
- plano Enterprise e limite de IA sob contrato, provável a partir de 10.000 contas.

**Divergência com `visual/dados/escala.csv`:** lá a infra é R$ 10 por conta (R$ 500 mil por mês com 50 mil contas). Pela conta acima, a infra fica abaixo de R$ 3 por conta, e o custo de verdade é a **IA: 70% a 100% do custo variável**. A margem do Essencial de R$ 97 depende de IA ≤ R$ 35 por conta. Esse é o trabalho do G4.

### 4.6 Riscos de robustez (diretos)

| Risco | Gravidade | Mitigação |
|---|---|---|
| Fornecedor único de IA (Anthropic) e cota por minuto | ALTA a partir de 3.000 contas | Fallback para "só as contas" (já existe, `ai_report.py:570-578`); segundo caminho para os mesmos modelos via Bedrock ou Vertex com o cliente da plataforma; pedir aumento de limite com antecedência |
| Vercel Queues em beta | MÉDIA | Plano de saída pela tabela `analise_jobs` (4.3) |
| Redis fora do ar = teto de IA furado | ALTA | Falha fechada (G4) |
| Região: funções fora do Brasil e banco no Brasil (ou o contrário) | MÉDIA | Pôr função, banco e Redis na mesma região; a disponibilidade de `gru1` e do Supabase em São Paulo ficou NÃO VERIFICADA |

---

## 5. Pergunta 5: banco de dados mais rápido

**Contexto:** o backend usa `supabase-py`, que fala HTTP com o PostgREST, com `service_role` (C13). Por isso o RLS hoje **não custa nada** e o Supavisor **não está no caminho**: o PostgREST tem pool próprio. Em ordem de ganho por esforço:

| # | Mudança | Onde | Ganho esperado | Esforço | Como medir antes e depois |
|---|---|---|---|---|---|
| 1 | Chave `(tenant_id, id_pedido, sku)` | nova migração; `src/historico.py:480` | **Correção de dado** (não é velocidade): pedido com vários itens deixa de perder linhas | 0,5 d | Teste com pedido de 3 SKUs na branch; `select count(*)` depois do upsert |
| 2 | Agregar no SQL (função `rpc` `metricas_periodo(tenant, desde, ate)` com `sum`/`count` por mês, canal e SKU) em vez de `select *` paginado | `src/historico.py:500-547`; `src/rotas/historico.py:63`, `:107`; `src/rotas/chat.py:294` | Para um 1º Sargento com ~20 mil linhas por ano: de 20 idas HTTP de 1.000 linhas mais pandas (estimo 1–3 s) para 1 ida de ~20–80 ms (HIPÓTESE). Elimina a paginação sem `ORDER BY` | 1–1,5 d | Tempo de `/api/dashboard` no log `registrar` e na aba Observability → API do Supabase; `EXPLAIN (ANALYZE, BUFFERS)` da função |
| 3 | Reusar o cliente Supabase (cache no módulo) | `src/historico.py:427-434` | Menos uma criação de cliente e uma negociação TLS por chamada (estimo 30–150 ms, HIPÓTESE) | 1 h | Tempo por rota no log, antes e depois |
| 4 | Índices: (a) parcial `decisoes_compra (tenant_id, criado_em) where resultado_calculado_em is null`; (b) `chat_logs`: passar `desde`/`ate` para o SQL (o índice `(tenant_id, criado_em)` já existe, `20261103120000_...sql:85`); (c) cobertura `pedidos_historico (tenant_id, data_venda) include (sku, canal, quantidade, preco_unitario, status_normalizado, custo_total_estimado)` para agregação só pelo índice | `src/decisoes.py:246-251`; `src/chat_logs.py:76-90`; migração nova | (a) e (b): de varredura de todas as linhas da empresa para leitura do intervalo; (c) só vale depois do item 2 | 0,5 d | `pg_stat_statements` (Observability → Query Performance): tempo médio e `shared_blks_read` por consulta |
| 5 | N+1 no fechamento: 1 `upsert` em lote ou uma função SQL | `src/decisoes.py:256-258` | De N idas para 1 | 0,5 d | Tempo de `POST /api/decisoes/resultado` com 200 decisões |
| 6 | Cache no Redis: agregados do dashboard por `(tenant, período)` com TTL de 10 min, apagados a cada upsert; resumo da análise por hash dos arquivos (mesmo upload não recalcula nem reconstrói o prompt) | `src/rotas/historico.py`; `src/rotas/chat.py` | Acerto de cache: 1 ida REST ao Upstash (estimo 5–20 ms na mesma região, HIPÓTESE) contra o item 2; reenvio da mesma planilha sem custo de CPU | 1 d | Taxa de acerto em log; comandos por dia no painel do Upstash (custo, U1) |
| 7 | Compute: Micro → Small (1.000 contas) → Medium (3.000) → Large (10.000) → XL (50.000) | painel | Conexões 60 → 90 → 120 → 160 → 240; RAM 1 → 16 GB (DADO S3) | minutos (< 2 min fora do ar, S4) | Observability → Database: CPU, memória e "Disk IO % consumed". Subir quando a CPU sustentar mais de 70% no pico, ou o IO consumido passar de 1% de forma recorrente (critério sugerido na documentação, S3) |
| 8 | Supavisor em transaction mode (porta 6543, sem prepared statements) **só se** o worker usar `psycopg` direto (por exemplo, `COPY` em massa no upsert de 100 mil linhas) | worker da fila | Importação em lote muito mais rápida que JSON via PostgREST (HIPÓTESE, medir); 200 a 3.000 clientes de pool por compute (S3) | 1 d | Tempo de upsert de 100 mil linhas: PostgREST × COPY |
| 9 | Réplica de leitura para dashboard e backtest | painel + segundo endpoint | Tira a leitura analítica do primário; custa um compute igual ao do primário (S5) | 0,5 d | CPU do primário no pico, antes e depois. **Só com 10.000 contas ou mais** |
| 10 | Particionar `pedidos_historico` por intervalo de `data_venda` (anual) | migração; a chave passa a incluir `data_venda` | Poda de partições nas consultas por período; manutenção (vacuum, reindex) por partição. Só vale com dezenas de milhões de linhas (HIPÓTESE): ~80 milhões por ano com 10.000 contas (4.2) | 2–3 d | `EXPLAIN` mostrando partições podadas; tempo do item 2 com 80 milhões de linhas |
| 11 | RLS como segunda barreira (não velocidade) | migração de policies | Hoje: custo zero (`service_role` ignora). Se passar a usar `authenticated` com policy, escrever `using (tenant_id = (select auth.jwt()->'app_metadata'->>'tenant_id'))` com `to authenticated`, filtro `.eq('tenant_id')` repetido e índice por `tenant_id` (já existe). A documentação mede 171–179 ms → 9 ms com essas práticas (S7). **`app_metadata`, nunca `user_metadata`** (o usuário edita o segundo) | 1–2 d | Teste de carga da rota com e sem a policy; `EXPLAIN` com `set role authenticated` |

**Recomendação:** fazer de 1 a 5 antes de 100 contas (cerca de 3 dias). O 6 entre 100 e 1.000. O 7 conforme a métrica. Do 8 ao 11, só quando a métrica pedir.

**Onde medir (resumo):**
- Supabase: Observability (Database, API, Query Performance / `pg_stat_statements`), `EXPLAIN (ANALYZE, BUFFERS)` no editor SQL da branch;
- app: tempo por rota no `registrar` (`src/registro.py`) e `carga.py` contra o preview;
- Upstash: comandos por dia no painel.

---

## 6. Perguntas 1, 2 e 6 (visão do CTO, curta)

### Pergunta 1: margens por patente

Não pesquisei taxas de marketplace nem Simples Nacional nesta sessão. **NÃO VERIFICADO pelo CTO**: ver `financeiro_margens_e_unit_economics.md`.

O que é técnico:
- o Alfred já tem a parte de taxas por canal no código (comunidade "Taxas de Canal" no grafo);
- cada taxa usada no cálculo precisa de **fonte e data no próprio dado** (arquivo em `knowledge/` com a URL oficial), porque as tarifas dos marketplaces mudam sem aviso.

### Pergunta 2: mercado e concorrentes

Fica com o CEO (`ceo_mercado_e_oferta.md`).

Ponto técnico, com fonte em `02_portoes_aptidao.md`, G14: UpSeller, Bling e Magiic já sugerem compra. O que defende o Alfred:
- integração de leitura que elimina a planilha de fornecedores, o maior atrito do G10;
- backtest da própria loja.

Os dois são código, e ficam depois dos bloqueantes.

### Pergunta 6: oferta por patente

**Custo variável por conta (seção 4.5):** IA de R$ 35 a 66, infra de R$ 0,3 a 2,5 e Stripe. Esse é o piso técnico do preço.

**Limites técnicos por plano (proposta):** prendem o custo e o tempo à arquitetura.

| Plano | SKUs | Mensagens com IA/dia | Análises/dia | Patentes |
|---|---|---|---|---|
| Essencial | até 300 | 5 | 1 | Soldado, Cabo, 3º Sargento |
| Pro | até 1.500 | 15 | 3 | 2º e 1º Sargento |
| Oficial | — | — | — | **não vender agora** |

Os 1.500 SKUs do Pro ficam abaixo do ponto em que a resposta passa de 4,5 MB (~1.200 SKUs). Isso exige a resposta enxuta ou o streaming da seção 4.3.

**Oficiais agora? Não.** Motivos:
- 3.000 a 5.000+ SKUs: resposta de 11 a 18 MB;
- 24 a 42 s por análise;
- multi-CNPJ e multiusuário inexistentes;
- custo de IA por conta acima do teto do Pro;
- exigência de integração e de SLA.

Atender Oficiais só depois da fila (4.3), da integração com ERP e de 1 loja grande real no G11.

O preço como fração do valor gerado fica com o CEO e o financeiro.

### Lacunas entre as faixas de patente

Faixas sem patente: R$ 5–10 mil, 20–30 mil, 60–70 mil e 200–500 mil.

**Proposta técnica (sem mudar a régua):**
- o produto grava o **faturamento mensal em número**;
- a patente é derivada de uma **tabela de faixas configurável** (fora do código);
- quem cai numa lacuna fica com a patente **inferior** e a marca `transicao=true`, até o fundador decidir a régua.

Assim a régua muda sem deploy, e as lacunas ficam visíveis nos relatórios. A faixa de R$ 200–500 mil é a mais sensível: fica entre o 1º Sargento e o Tenente e mistura os dois perfis de SKU.

---

## 7. Próximos passos de 24 a 72 horas

| Prazo | Ação | Dono | Pronto quando |
|---|---|---|---|
| 24 h | C1: rotas pesadas `async def` → `def`; rodar `carga.py --usuarios 10` com 1 processo | CTO | p95 ≤ 2× a latência de 1 pedido |
| 24 h | C3: teste que reproduz o pedido com vários SKUs contra Postgres local; migração da chave | CTO | Teste vermelho → verde |
| 24 h | Pedir: chave de teste da Anthropic com limite de gasto; projeto de preview na Vercel; branch do Supabase; Upstash de teste; chaves de teste do Stripe; liberar `vercel.com` e `supabase.com` na rede desta sessão | Fundador | Credenciais no ambiente (nunca no chat nem no repositório) |
| 48 h | G2: deploy de preview com rollback executado | CTO | URL e tempo de rollback anotados |
| 48 h | G1: `isolamento_supabase.py` na branch | CTO | 0 falhas |
| 72 h | G4: 3 a 5 chamadas reais, custo por mensagem medido, cache ligado, falha fechada sem Redis | CTO | Custo real ≤ US$ 0,07 por mensagem; teste de 20 simultâneos dentro do teto |
| 72 h | Confirmar na página Limits do Console os RPM, ITPM e OTPM do tier atual para Sonnet 5 / 5.5 (A7) | Fundador | Números anotados neste arquivo |
| Contínuo, desde o dia 1 | G8 (CNPJ, DPO, jurídico) e recrutamento de 3 lojas para o G11 | Fundador e CEO | DPAs aceitos; 1 loja com dados autorizados |

Depois de qualquer mudança de código, rodar `graphify update .`. O CLI `graphify` **não está instalado nesta sessão**: usei `graphify-out/graph.json` direto para localizar os nós antes de ler o código.
