# PROGRESSO: Alfred pronto para vender

Branch: `feat/alfred-pronto`. Releia este arquivo no começo de cada sessão e continue do item atual.
Evidências de cada item: `avaliacao_comercial/evidencias/<item>.md`.

## Item atual

Nenhum: itens 0 a 12 e G8 estão concluídos ou bloqueados só por motivos da seção 7 (`PENDENCIAS_HUMANAS.md`). Relatório final em `RELATORIO_FINAL.md`.

## Lista de tarefas

| # | Item | Status | Commit | Evidência |
|---|---|---|---|---|
| 0 | Correções iniciais (rotas `def`, chave com SKU, sem `/api/report`) | **concluído** | ver `git log` (item 0) | `evidencias/item0.md` |
| 1 | G2 ambiente seguro com rollback | bloqueado (seção 7) | — | — |
| 2 | G1 isolamento | **parcial**: RLS por `app_metadata`, teste de rotas e ataques no CI; falta rodar contra a branch do Supabase (seção 7) | ver `git log` (item 2) | `evidencias/item2.md` |
| 3 | B/G4 orçamento de IA | **concluído no ambiente substituto**; custo real por mensagem não verificado (precisa chave Anthropic de teste) | ver `git log` (item 3) | `evidencias/item3.md` |
| 4 | C/G3 cobrança | **concluído no ambiente substituto**; roteiro no Stripe modo teste pendente (seção 7) | ver `git log` (item 4) | `evidencias/item4.md` |
| 5 | A roteamento Haiku/Sonnet | **código pronto; aceite de 60 perguntas não verificado** (sem chave Anthropic). Haiku restrito a Recruta e Cabo até o aceite passar | ver `git log` (item 5) | `evidencias/item5.md` |
| 6 | D fila de análises | **concluído no ambiente substituto** (backend e tela, testada em navegador com API e Storage simulados); falta o teste no Storage/Vercel (seção 7) | ver `git log` (item 6) | `evidencias/item6.md` |
| 7 | Banco (P5) | **concluído no ambiente substituto**; repetir na branch do Supabase (seção 7) | ver `git log` (item 7) | `evidencias/item7.md` |
| 8 | E segurança | **concluído no ambiente substituto**; pentest externo e as 20 frases contra o modelo real na seção 7 | ver `git log` (item 8) | `evidencias/item8.md` |
| 9 | F Sentry | **concluído no ambiente substituto** (Sentry falso); DSN real e regras de notificação na seção 7 | ver `git log` (item 9) | `evidencias/item9.md` |
| 10 | G9 previsão | **concluído (dados sintéticos)**: método por SKU pelo menor erro recente; Alfred ≤ melhor baseline nos 3 conjuntos, viés de novembro +0,6%. Resultado em loja real depende do G11 | ver `git log` (item 10) | `evidencias/item10.md` |
| 11 | G teste de carga de aceite | **parcial (ambiente substituto)**: 3.000 contas, 0 erro 5xx; análise de 1.000 SKUs p95 32,9 s com a fila separada (passa); chat com contexto de 1.000 SKUs e 30 conversas simultâneas p95 8,2 a 11,1 s nesta máquina de 4 núcleos (não passa; o servidor gasta 0,1 a 0,7 s por mensagem, o resto é fila); custo −29% contra a estimativa (fora de ±20%, divisor de tokens é hipótese). Repetir no preview com o modelo real (seção 7) | ver `git log` (item 11) | `evidencias/item11.md` |
| 12 | Reavaliação dos portões | **concluído**: 2 de 15 passaram (G4 no substituto, G9 em dados sintéticos); nota 37/100; INAPTO. Varredura de segredos sem segredo real; agendamentos em `vercel.json` | ver `git log` (item 12) | `00_VEREDITO.md`, `02_portoes_aptidao.md`, `evidencias/varredura_segredos.md` |
| — | G8 LGPD (parte de código, em paralelo) | **código concluído**: exclusão ao cancelar, retenção de 1 a 12 meses, `/privacidade` com os 6 operadores; a exclusão pelo titular passou a apagar a fila e as planilhas. CNPJ, DPO, DPAs e agendamento na seção 7 | ver `git log` (G8) | `evidencias/g8.md` |

## Bloqueios

| Item | Motivo | Quem resolve |
|---|---|---|
| 1 (G2), e os testes reais de 2, 3, 4, 5, 6, 7, 8, 9 e 11 | Não há projeto de preview na Vercel, branch do Supabase, Upstash de teste nem chaves de teste do Stripe/Anthropic neste ambiente. Criar uma branch do Supabase gera cobrança na conta da pessoa | Fundador (ver `PENDENCIAS_HUMANAS.md`) |

## Decisões tomadas

- O prompt manda ler `avaliacao_comercial/07_plano_agentes/` e `08_escala_1000_5000/`. No repositório, o plano dos agentes está em `avaliacao_comercial/plano_agentes/` (mesmo conteúdo da pasta `07_plano_agentes/` do zip). **A pasta `08_escala_1000_5000/` (plano_escala_1000_5000.md e modelo_escala.py) não existe no repositório nem no pacote gerado nesta sessão.** As cotas por plano (seção 5.1 dela) serão definidas a partir de `plano_integrado.md` e `financeiro_margens_e_unit_economics.md`, e marcadas como decisão provisória.
- Ambiente de teste substituto, enquanto o G2 não existe: Postgres 16 local com os papéis do Supabase (`scripts/testar_migracoes.sh`), Redis local (`redis-server`) e IA simulada (`auditoria_100usuarios/servidor_stub.py`). Isso prova o código, não o ambiente real; cada evidência diz qual dos dois foi usado.
- `ruff check .` falhava em 3 roteiros de análise commitados antes (`avaliacao_comercial/plano_agentes/*.py`, `visual/gerar_graficos.py`). Corrigido com exceções de estilo só para esses roteiros e 1 correção de sintaxe compatível com Python 3.10.
- Item 3: o prompt pede "100% só Haiku" e também "gasto ≤ 20% do preço". As duas regras só valem juntas se o Haiku rodar dentro dos 20%: o teto duro é 20% do preço e o "100%" mostrado ao usuário é esse teto dividido por 1,25. Cotas por plano provisórias em `src/orcamento_ia.py` (`PLANOS`). Sem Redis e fora do modo local, a IA fica desligada (falha fechada).
- Item 3: `src/cota_ia.py` (teto diário antigo) deixou de ser usado pela rota de chat; fica até uma limpeza futura.
- Item 4: "bloquear inadimplente" e "carência de 5 dias, depois Recruta" juntos: inadimplente é bloqueado na hora (402, pagar no portal); passados 5 dias sem pagar, a conta volta a entrar como Recruta (grátis), sem apagar dado. Conta sem assinatura nenhuma continua recebendo 402 (o funil do Recruta grátis para quem nunca assinou não existe no código; decisão de produto).
- Item 4: o plano sai do price do Stripe por `ALFRED_PLANO_POR_PRICE`; price desconhecido vira Recruta.

- Item 6: fila por `analise_jobs` + `pegar_job_analise()` (skip locked), não Vercel Queues: funciona com o banco que já existe e dá para testar sem conta nova. `maxDuration` foi para 300 s; a memória de 4 GB se ajusta no painel (Fluid Compute).

- Item 11: o disjuntor global de IA (padrão US$ 30/dia) bloqueia a partir de ~1.100 mensagens Sonnet por dia somando todas as contas. Com 3.000 contas ele abre (falha fechada, correto). O valor de produção é decisão do fundador (seção 7); o teste de carga usa US$ 1.000.
- Item 11: a resposta do chat não devolve mais o contexto quando ele não mudou; o navegador mantém o seu (`index.html` só troca o contexto quando o campo vem).

## Divergências entre documento e código

| Documento | Diz | Código | Vale |
|---|---|---|---|
| Prompt, item 0 | Remover `/api/report` | Existia em `src/rotas/analises.py:318`, já com reserva de cota | Removida |
| `cto_plano_tecnico.md` | Chave em `src/ingest.py:1030` | O dedup do ingest já usava (id_pedido, sku); o erro estava na restrição do banco e no upsert de `src/historico.py` | Corrigido no banco e no upsert |

## Ferramentas ausentes

- `graphify` não está instalado neste container: `graphify update .` não foi rodado depois das mudanças (regra do CLAUDE.md).
