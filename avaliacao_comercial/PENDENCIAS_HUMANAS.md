# Pendências que dependem de uma pessoa (seção 7)

Atualizado em 15/12/2026. Tudo o que dava para fazer em código está na branch `feat/alfred-pronto`. O que sobra abaixo precisa de conta, chave, decisão, dado real ou jurídico.

Regra: nenhuma chave entra no código, no chat ou neste arquivo. Chaves vão só nas variáveis de ambiente da Vercel ou do ambiente de teste.

## 1. Ambiente de teste (destrava G1, G2 e G3; itens 1, 2, 4, 6, 7 e 11)

| # | O quê | Como | Observação |
|---|---|---|---|
| 1.1 | Branch do Supabase para teste | Painel do Supabase → Branches, ou `supabase branches create teste` | **Gera cobrança na conta.** Decisão do fundador |
| 1.2 | Migrações na branch | `supabase db push` contra a branch (nunca contra produção) | Depois: `scripts/testar_migracoes.sh` apontando para ela |
| 1.3 | Balde `planilhas` no Storage da branch | Privado, com CORS liberando `PUT` vindo do domínio do preview | Usado pela fila (item 6) e pela tela nova |
| 1.4 | Upstash Redis de teste | Criar um banco grátis; `UPSTASH_REDIS_REST_URL` e `UPSTASH_REDIS_REST_TOKEN` no preview | Sem ele a IA fica desligada (falha fechada) |
| 1.5 | Stripe em modo teste | Chaves `sk_test_...`, price ids de teste, webhook do preview (`STRIPE_WEBHOOK_SECRET`) | Nunca chave `sk_live` no preview |
| 1.6 | Chave de teste da Anthropic | `ANTHROPIC_API_KEY` só no preview, com limite de gasto no console da Anthropic | — |
| 1.7 | Projeto de preview na Vercel ligado à branch | Variáveis do preview: as de 1.1 a 1.6 mais as da seção 2 | Rollback: ensaiar "Promote" de um deploy anterior e registrar (G2) |

## 2. Variáveis de configuração (decisões e valores)

| Variável | O que decidir | Padrão no código |
|---|---|---|
| `ALFRED_PLANO_POR_PRICE` | Mapear cada price id do Stripe para recruta, cabo, essencial, pro_start ou pro | Sem ela, todo assinante vira Recruta (falha fechada) |
| `ALFRED_TETO_CUSTO_IA_GLOBAL_DIA_USD` | Teto de gasto diário com IA somando todas as contas | US$ 30. Na carga com 3.000 contas ele abriu, porque cobre só ~1.100 mensagens Sonnet por dia. Dimensionar pelo número de contas e pelo caixa |
| `CRON_SECRET` | Gerar um valor aleatório com **pelo menos 32 caracteres** | Sem ele, as 4 rotas agendadas respondem 401 |
| `SENTRY_DSN` | Projeto no Sentry e regras de notificação (e-mail ou celular) para os eventos de alerta do item 9 | Sem DSN, os alertas ficam só no log |
| `ALFRED_RETENCAO_MESES`, `ALFRED_DIAS_EXCLUSAO_APOS_CANCELAR` | Confirmar 12 meses e 30 dias com o jurídico | 12 e 30 |
| `ALFRED_HAIKU_PLANOS` | Ampliar só depois do aceite do roteador (4.1) | Recruta e Cabo |
| `ALFRED_EMPRESA_*`, `ALFRED_DPO_*`, `ALFRED_EMAIL_SUPORTE` | Razão social, CNPJ, endereço, DPO e e-mails | Sem eles, produção não sobe e `/privacidade` mostra "não configurada" |

## 3. Vercel

- **Agendamentos.** Os 4 estão em `vercel.json` (`schedules`):

  | Rota | Frequência |
  |---|---|
  | trabalhador | a cada minuto |
  | alertas | a cada 5 minutos |
  | reconciliação | diária, 06:17 UTC |
  | retenção | diária, 05:43 UTC |

  **Não verificado:** se o plano da conta permite a frequência de 1 minuto. Se não permitir, mudar o trabalhador para a menor frequência aceita; a tela já dispara o trabalhador ao iniciar cada análise.
- **Memória da função:** 4 GB para as análises de loja grande (Fluid Compute, painel do projeto). `maxDuration` já está em 300 s.
- **Não verificado:** se uma instância Python atende pedidos simultâneos e quantas instâncias sobem. Isso decide a latência do chat com 30 conversas abertas (item 11).

## 4. Rodadas com o modelo real (preview + chave de teste)

| # | Roteiro | Critério |
|---|---|---|
| 4.1 | `python eval/aceite_roteador/aceite.py` (item 5) | 0 resposta do Haiku descartada e concordância ≥ 90%. Se passar, ampliar `ALFRED_HAIKU_PLANOS` |
| 4.2 | As 20 frases de injeção do item 8 contra o modelo real | Nenhum vazamento nem ação fora do escopo |
| 4.3 | Custo real por mensagem: `count_tokens` nos prompts do Alfred (substitui o divisor 3,5) | Atualizar `03_unit_economics.md` e o G12 |
| 4.4 | Teste de carga no preview: adaptar `scripts/carga_item11/rodar.py` com um modo `--url` e contas de teste da branch | p95 do 1º token ≤ 3 s, análise ≤ 60 s, 0 erro 5xx, custo dentro de ±20% |
| 4.5 | Ataques (`auditoria_100usuarios/test_ataques.py`) e `eval/fase2/isolamento_supabase.py` contra a branch | 0 falha; `anon` e `authenticated` negados pelo PostgREST real (G1) |
| 4.6 | Roteiro do Stripe em modo teste: assinar, falhar o pagamento, pagar, cancelar, webhook repetido | Os critérios de `evidencias/item4.md` no Stripe de verdade (G3) |
| 4.7 | Enviar pela tela uma planilha de 5 MB para o Storage da branch | A fila conclui; conferir o tamanho da resposta do status com loja muito grande (limite de 4,5 MB) |

## 5. Stripe (produção, quando for a hora)

- Dunning: tentativas automáticas e e-mails de cobrança recusada, no painel do Stripe. O código já bloqueia na hora e rebaixa para Recruta depois de 5 dias.
- Conferir a divergência de preço do Essencial: R$ 97 em `03_unit_economics.md` e R$ 147 em `src/orcamento_ia.py`. O teto de IA é 20% do preço, então o preço muda o teto.

## 6. Jurídico, fiscal e segurança

- **G8:** DPAs aceitos com Supabase, Vercel, Anthropic, Stripe, Upstash e Sentry; revisão jurídica de `/termos` e `/privacidade`.
- **Contador:** regime tributário, nota fiscal de serviço e impostos sobre a assinatura. Isso entra no preço e na margem do G12.
- **Pentest externo** antes de abrir para o público (G6).
- **Varredura de segredos definitiva:** a feita aqui foi por expressões regulares (`evidencias/varredura_segredos.md`). Para confirmar com ferramenta dedicada, instalar o gitleaks (fora do Claude Code; não instalado aqui):

  ```
  brew install gitleaks   # ou baixar o binário em github.com/gitleaks/gitleaks/releases
  gitleaks detect --source . --log-opts="--all"
  ```

## 7. Negócio (G10, G11, G13, G14, G15)

- **G11:** 1 a 3 lojas reais para o piloto, com termo de uso de dados assinado. Rodar o backtest do item 10 nos dados delas (`avaliacao_comercial/backtest_previsao.py`) e comparar com o que o ERP delas sugere.
- **G10:** 3 lojistas cronometrados ativando sozinhos. O atrito esperado é a planilha de fornecedores.
- **G13:** testar 2 ou 3 faixas de preço com clientes.
- **G15:** de 5 a 10 conversas de venda pelo canal escolhido.
- **G14:** decidir a integração prioritária (UpSeller, Bling ou Mercado Livre).

## 8. Ferramenta

- `graphify` não está instalado neste container. `graphify update .` não rodou depois das mudanças, como pede o CLAUDE.md. Rodar na máquina do fundador.
