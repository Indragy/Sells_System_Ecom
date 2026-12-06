# Auditoria: o Alfred aguenta 100 usuários?

Data: 06/12/2026. Código auditado: commit `85ba715` (branch `claude/alfred-fase-1-piloto-4hwtmz`).
Máquina de teste: nuvem de desenvolvimento, 4 núcleos, 16 GB. IA simulada por um stub
(`servidor_stub.py`), sem gasto de crédito. Nenhum dado real, nenhum acesso a produção.
Todos os scripts, logs e dados fictícios estão em `auditoria_100usuarios/`.

## 1. Veredito

**REPROVADO.** Concorrência: com 25 usuários simultâneos, 14 a 99% dos pedidos passam de 60 s. Tamanho: na Vercel, a requisição com 3 planilhas de 4 MB e a resposta de loja média ou grande estouram o limite de 4,5 MB. IA: a análise inteira vai para o prompt, e loja com mais de ~850 SKUs não cabe na janela de contexto. Ainda não comprovados: deploy, isolamento no Supabase real e dados legais.

## 2. Os 10 tópicos

| # | Tópico | Status | Evidência | Gravidade |
|---|---|---|---|---|
| 1 | Testes existentes | PASSOU | 733 passaram, 1 pulado (voz, falta `faster_whisper`), 0 falhas, em 2 rodadas (76 s e 68 s): `logs/pytest_rodada1.txt`, `logs/pytest_rodada2.txt`. Lint ok (`ruff`). Sem type check (mypy não instalado). **Nenhum teste usa banco real**: todos usam clientes falsos (`_ClientFalso` ×27, `_SupabaseFalso`, `_BancoFalso`) | MÉDIA (falta teste com banco real) |
| 2 | Isolamento entre clientes | PASSOU no código / NÃO VERIFICADO no Supabase real | Todas as rotas com dado de cliente exigem login e tiram o `tenant_id` do token (lista de rotas: 42 com `_usuario_assinante`/`_usuario_autenticado`). `decisoes.py:115-117` força o tenant do token. Ataques rodados: `test_ataques.py`, **47/47 passaram em 2 rodadas** (`logs/ataques_final.txt`), cobrindo leitura cruzada, IDs de outra empresa, tenant no corpo e na URL, análise assinada de outra empresa, decisões e histórico. Postgres 16 local com os papéis do Supabase: `anon` e `authenticated` recebem "permission denied" para ler e gravar nas 6 tabelas (`logs/rls_postgres.txt`). **Mas o RLS não separa empresa de empresa**: o backend usa `service_role`, que ignora o RLS; o isolamento depende só do filtro no código | BLOQUEANTE até rodar no Supabase real |
| 3 | Autenticação e abuso | PASSOU com ressalvas | 401 sem token e com token falso em 24 rotas; 429 após 20 tokens falsos (`protecao.py:53`). Upload: `.exe` e `.xlsm` recusados, 4 MB+1 recusado, ZIP bomba de 200 MB, ZIP com `../` e ZIP aninhado não derrubam (`test_ataques.py`). ZIP lido só em memória, usa só o nome-base (`ingest.py:217-223`). Fórmula de planilha não executada e neutralizada na exportação. CSP com `img-src 'self'`, sem CORS aberto. **Ressalvas:** (a) limite só por IP, não por conta: 150 pedidos da mesma conta em 150 IPs passaram todos (`test_nao_ha_limite_por_conta_so_por_ip`); (b) sem Redis, o limite fica na memória de cada instância (`protecao.py` cai para a memória se o Redis falha); (c) **`/api/report` chama a IA sem o teto de gasto** (`rotas/analises.py:317-341`; o teto só é checado no chat, `rotas/chat.py:225`) | ALTA |
| 4 | Capacidade sob carga | **FALHOU** | Ver seção 3. A rota do chat é `async def` (`rotas/chat.py:57`), mas faz o cálculo pesado (`chat.py:135`, `:154`) e a chamada à IA síncrona (`chat.py:218`) dentro do loop: **um pedido por vez por processo**. 1 processo, 25 simultâneos: 25 pedidos com 155 s (`logs/carga.jsonl`). Requisição de 3×4 MB = 12 MB contra os 4,5 MB da Vercel; resposta de 11 MB (3.000 SKUs) e 17,8 MB (5.000 SKUs) (`logs/tamanho_resposta.txt`). Não há fila nem processamento assíncrono | BLOQUEANTE |
| 5 | Banco e infraestrutura | PASSOU parcial / NÃO VERIFICADO | 6 migrations aplicam do zero e de novo sem erro (`logs/migracoes.txt`). Índices por tenant em todas as tabelas filtradas (`20261103120000_...sql:83-86`, chaves primárias com `tenant_id`). Sem SQL cru. **Não verificados:** pool de conexões do Supabase (cria um cliente por chamada, `historico.py:427-434`), backup e restauração, limites dos planos. Redis fora do ar: limite e teto de IA **caem para a memória por instância** (falha aberta entre instâncias) | ALTA |
| 6 | IA: custo, qualidade e segurança | **FALHOU** | **O payload inteiro vai para o prompt sem corte** (`ia_prompts.py:433-439`): 68 mil caracteres (18 SKUs), 2,0 milhões (500), 12,4 milhões (3.000), 20,2 milhões (5.000) por chamada (`logs/stub_chamadas.jsonl`). Janela do modelo: 1 milhão de tokens (referência oficial, 03/11/2026). Acima de ~850 SKUs, a IA sempre falha e cai na resposta sem IA. Em 500 SKUs, cerca de US$ 1,16 por mensagem (estimativa), e cada rodada de ferramenta reenvia tudo (até 4 rodadas por mensagem, `ia_prompts.py:377`). Teto por empresa: US$ 2/dia (`cota_ia.py:20-24`), checado **antes** de gastar e somado **depois** (`chat.py:225` e `:315`): pedidos simultâneos passam juntos. **Não há teto global do sistema.** Preços da tabela conferem para o Sonnet 5 (US$ 2/US$ 10). Falha da IA (429, timeout): degrada para resposta só com as contas, com documentos, sem 500 (`ai_report.py:570-578`, testado). Prompt injection na camada do código: 11 casos passaram (`test_pi01`..`test_pi11`). Comportamento real do modelo: **NÃO VERIFICADO** (sem chave). Validador barra número inventado (`test_pi08`). Cálculo: 3 de 4 casos batem com o cálculo independente; pouco histórico diverge (seção 3) | BLOQUEANTE |
| 7 | Cobrança e conta | PASSOU no código / NÃO VERIFICADO no Stripe real | Webhook valida assinatura antes de ler o corpo (`assinatura.py:230-243`), ignora evento fora de ordem (`:180-188`), é idempotente; 22 testes em `tests/test_assinatura.py` (teste grátis, inadimplência, cancelamento, outro plano). LGPD: exclusão apaga as 6 tabelas da empresa, incluindo `dados_empresa` (`conta.py:28-35`). Logs da Vercel e Stripe não são apagados (fora do alcance do código). Stripe real (modo teste) não exercitado | ALTA |
| 8 | Operação e observabilidade | **FALHOU** / NÃO VERIFICADO | Logs estruturados com segredos mascarados (`registro.py`). Health check só devolve `{"status":"ok"}` e não testa banco, Redis nem IA (`rotas/paginas.py:160-162`). Sentry opcional e não configurado. Não há alerta. Rollback documentado só para incidente (`docs/RESPOSTA_A_INCIDENTE.md`). **Deploy em produção: NÃO VERIFICADO** (`docs/OPERACAO.md:39-44` diz que falta comprovar). Subida valida variáveis e recusa produção sem login (`api/index.py:54-75`) | BLOQUEANTE |
| 9 | LGPD | **FALHOU** | A página `/privacidade` sai com 12 trechos "pendente" e 11 "não configurada" (curl da página). Faltam razão social, CNPJ, endereço, DPO e e-mail (`conta.py:33-40`). Retenção documentada (`docs/PRIVACIDADE_E_RETENCAO.md`). Contratos com operadores (Supabase, Vercel, Stripe, Anthropic) e transferência internacional: NÃO ENCONTRADO | BLOQUEANTE |
| 10 | Dependências e código | PASSOU | `pip-audit -r requirements.txt`: nenhuma vulnerabilidade conhecida. Scanner de segredos no código e em todo o histórico do git: 0 achados. Sem `eval`, `exec`, `pickle`, `yaml.load`, `shell=True` ou SQL cru em `src/` e `api/`. `/modelos/{nome}` usa lista fechada (`paginas.py:49-52`). `npm audit` não rodado em `alfred-mcp/` e `deploy/cloudflare/` (fora do produto) | BAIXA |

## 3. Números medidos

**Uma análise por vez, IA simulada em 6 s** (`logs/base_1usuario.jsonl`):

| Planilha | Linhas de venda | SKUs | Tempo | Memória | Resposta | Prompt da IA |
|---|---|---|---|---|---|---|
| pequena (`data/`) | ~1,6 mil | 18 | 6,2 s | 163 MB | 58 KB | 68 mil caracteres |
| média | 61 mil | 500 | 9,6 s | 215 MB | 1,8 MB | 2,0 milhões |
| máxima (4,0 MB) | 104 mil | 3.000 | 23,6 s | 342 MB | **11,0 MB** | 12,4 milhões |
| ZIP (3,5 MB → 24 MB) | 625 mil | 5.000 | 41,7 s | 605 MB | **17,8 MB** | 20,2 milhões |

**Concorrência** (4 processos locais, IA simulada em 6 s; `logs/carga_4proc.jsonl`):

| Usuários | Planilha | p50 | p95 | Máximo | Erro | Acima de 60 s |
|---|---|---|---|---|---|---|
| 25 | pequena | 87 s | 87 s | 87 s | 0% | 14 de 25 |
| 50 | pequena | 149 s | 155 s | 155 s | 0% | 49 de 50 |
| 100 | pequena | 316 s | 316 s | 316 s | 0% | 99 de 100 |
| 25 | média | 48 s | 86 s | 86 s | 0% | 11 de 25 |
| 25 | máxima | 203 s | 286 s | 286 s | 0% | 23 de 25 |
| 10 | ZIP | 321 s | 321 s | 321 s | 0% | 9 de 10 |

Com 1 processo e 25 usuários: os 25 levaram 155 s (`logs/carga.jsonl`). Localmente não houve erro porque não há teto de tempo; na Vercel, tudo acima de 60 s viraria erro.

- **Capacidade máxima comprovada:** cerca de 10 análises pequenas simultâneas dentro de 60 s, neste servidor de 4 processos. Uma análise sozinha, de até 5.000 SKUs e 625 mil linhas, termina em 42 s localmente. Mas a resposta não passa pelo limite da Vercel acima de ~1.200 SKUs (extrapolado de 1,8 MB para 500 SKUs).
- **Ponto de ruptura:** 25 simultâneos (p95 de 87 s contra o teto de 60 s).
- **Taxa de erro local:** 0% em todas as rodadas (sem teto de tempo local).
- **Custo de IA (estimativa por caracteres ÷ 3,5, Sonnet 5 a US$ 2/US$ 10; não medido com chamada real):**

| Porte da loja | Custo por mensagem | Conta com 10 mensagens/dia | 100 contas/mês |
|---|---|---|---|
| 18 SKUs | ~US$ 0,07 | ~US$ 0,70/dia | ~US$ 2.100 |
| 100 SKUs | ~US$ 0,25 | bate no teto de US$ 2/dia | até ~US$ 6.000 |
| 500 SKUs | ~US$ 1,16 | teto atingido em 2 mensagens | — |
| 850+ SKUs | IA não roda (estoura a janela) | — | — |

  Teto teórico: US$ 200/dia (100 × US$ 2), mas ele não é rígido: pedidos simultâneos passam antes de o gasto ser somado, e `/api/report` fica fora do teto.

## 4. Bloqueantes, em ordem de prioridade

| # | Bloqueante | Correção | Esforço | Como validar |
|---|---|---|---|---|
| 1 | Pedidos em fila na mesma instância (`async def` com trabalho síncrono) | Trocar a rota para `def` (o FastAPI roda em threads) ou usar `run_in_threadpool` no cálculo e na IA; IA com cliente assíncrono | 0,5–1 dia | Rodar `carga.py --usuarios 25` com 1 processo: p95 perto da latência de 1 pedido |
| 2 | Limite de 4,5 MB da Vercel (requisição de até 12 MB; resposta de até 17,8 MB) | Upload direto para armazenamento (Vercel Blob ou Supabase Storage) e processamento a partir dele; resposta só com o resumo e o plano; análise completa guardada no servidor por ID, sem ida e volta pelo navegador | 2–4 dias | Deploy de preview + `carga.py` apontando para ele com a planilha máxima e o ZIP |
| 3 | Payload inteiro no prompt (estoura contexto e custo) | Mandar à IA só um resumo (top N SKUs por urgência e valor, totais) e deixar o resto nas ferramentas; cache do system prompt já existe | 1–2 dias | Log de tokens por chamada; 500 e 5.000 SKUs abaixo de ~30 mil tokens |
| 4 | Análise longa sem fila | Limite claro por tamanho (SKUs e linhas) com mensagem, ou fila assíncrona (job + consulta de status) | 1 dia (limite) / 3–5 dias (fila) | Planilha acima do limite recebe recusa clara; ZIP de 5.000 SKUs termina sem estourar 60 s |
| 5 | Deploy não comprovado | Deploy de preview idêntico à produção, com Supabase de branch, Redis e Stripe em modo teste | 1 dia | Login, upload, resposta, webhook de teste do Stripe; anotar a URL e os passos |
| 6 | Isolamento não testado no Supabase real | Rodar `eval/fase2/isolamento_supabase.py --confirmo-branch <ref>` na branch | 2 h | 0 falhas no relatório do script |
| 7 | Teto de IA furável e `/api/report` sem teto | Reservar o gasto antes da chamada (Redis `INCRBYFLOAT` com estimativa), teto global diário, teto também em `/api/report`, ou desligar a rota antiga | 0,5 dia | Teste com 20 pedidos simultâneos da mesma conta: só passa o que cabe no teto |
| 8 | Dados legais e DPO vazios | Preencher `ALFRED_EMPRESA_*` e `ALFRED_DPO_*`; listar operadores e transferência internacional na política | 0,5 dia + jurídico | `/privacidade` sem "pendente" |
| 9 | Sem monitoramento nem alerta | Sentry (`SENTRY_DSN`) + monitor externo do `/api/health`; health checando banco e Redis | 0,5 dia | Derrubar o Redis no preview e receber o alerta |

## 5. Plano em 3 fases

**(a) Antes do 1º cliente pagante:** bloqueantes 1, 3, 5, 6, 7 e 8. Mais o limite por tamanho (parte do 4), com mensagem clara. Mais 3 a 5 chamadas reais à IA com chave de teste, medindo custo e latência. Até lá, só diagnóstico em modo local, operado por você.

**(b) Antes de 10 contas:** bloqueante 2 (upload por armazenamento e resposta enxuta), bloqueante 9 (monitoramento), limite por conta além do limite por IP, backup e restauração testados, teste de carga no preview com 25 simultâneos.

**(c) Antes de 100 contas:** fila assíncrona para análises grandes, teto de gasto global, teste de carga com 50 e 100 simultâneos no preview, revisão dos limites dos planos (Supabase: conexões e linhas; Upstash: comandos/dia; Vercel: invocações e memória), contrato com os operadores e registro das operações de tratamento.

## 6. Limite seguro de hoje

- **Pode aceitar agora:** diagnósticos em modo local, um cliente por vez, com você operando. Lojas de até ~500 SKUs têm IA e resposta de tamanho aceitável; lojas maiores recebem só as contas.
- **Não suporta:**
  - SaaS público na Vercel com qualquer concorrência relevante. O deploy não foi comprovado, e 25 simultâneos já passam de 60 s localmente;
  - upload de 3 planilhas de 4 MB numa requisição;
  - IA em lojas com mais de ~850 SKUs;
  - follow-up de chat em lojas com mais de ~1.200 SKUs (resposta acima de 4,5 MB).
- **Contas pagantes simultâneas no SaaS hoje:** 0 recomendadas, até os bloqueantes da fase (a) estarem resolvidos.

## 7. Riscos de negócio

| Risco | Probabilidade | Impacto | Por quê |
|---|---|---|---|
| Análise que não termina ou dá erro | **Alta** | Alto | Fila por instância, limite de 4,5 MB e teto de 60 s (seções 3 e 4) |
| Custo de IA fora do previsto | **Média-alta** | Médio | Prompt cresce com o número de SKUs; teto furável por concorrência; `/api/report` sem teto; sem teto global |
| Loja grande sem IA, sem perceber | Alta | Médio | Acima de ~850 SKUs a IA sempre falha e cai na resposta sem IA (a mensagem avisa, mas o produto prometido não entrega) |
| Vazamento entre clientes | Baixa (pelo código) | Crítico | Código testado com 47 ataques; RLS nega tudo aos papéis públicos; falta só o teste no Supabase real |
| Cobrança errada | Baixa-média | Alto | Webhook bem testado com falso; nunca exercitado no Stripe real |
| Autuação LGPD | Média | Alto | Política sem controlador e sem DPO; operadores não listados |

## 8. O que não consegui testar e o que preciso

| Não testado | Por quê | O que preciso |
|---|---|---|
| 3 a 5 chamadas reais à IA (custo, latência, prompt injection real) | Sem chave neste ambiente | Chave de teste com limite de gasto em `ANTHROPIC_API_KEY`, numa sessão nova |
| Comportamento na Vercel (concorrência por instância, limite de 4,5 MB, memória, 60 s) | Sem deploy | Projeto de preview na Vercel e permissão para fazer deploy de preview |
| Isolamento e RLS no Supabase real (PostgREST, `auth.uid`) | Sem projeto de teste | Branch do Supabase (URL, chave anon, service role) |
| Stripe real | Sem conta de teste | Chaves de modo teste e segredo do webhook |
| Redis caindo em produção | Sem Upstash | Banco Upstash de teste |
| Backup e restauração | Depende do plano do Supabase | Acesso ao painel da branch |
| CPU e memória por processo nas rodadas com 4 processos | O monitor leu o processo mestre (erro meu); valem as medições de 1 processo | — (refazer com monitor por processo filho, se precisar) |
