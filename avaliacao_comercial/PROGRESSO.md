# PROGRESSO: Alfred pronto para vender

Branch: `feat/alfred-pronto`. Releia este arquivo no começo de cada sessão e continue do item atual.
Evidências de cada item: `avaliacao_comercial/evidencias/<item>.md`.

## Item atual

1 (G2): bloqueado por conta/chave (seção 7). Seguindo para o item 2 (G1) na parte que não depende do ambiente de teste.

## Lista de tarefas

| # | Item | Status | Commit | Evidência |
|---|---|---|---|---|
| 0 | Correções iniciais (rotas `def`, chave com SKU, sem `/api/report`) | **concluído** | ver `git log` (item 0) | `evidencias/item0.md` |
| 1 | G2 ambiente seguro com rollback | bloqueado (seção 7) | — | — |
| 2 | G1 isolamento | pendente | | |
| 3 | B/G4 orçamento de IA | pendente | | |
| 4 | C/G3 cobrança | pendente | | |
| 5 | A roteamento Haiku/Sonnet | pendente | | |
| 6 | D fila de análises | pendente | | |
| 7 | Banco (P5) | pendente | | |
| 8 | E segurança | pendente | | |
| 9 | F observabilidade | pendente | | |
| 10 | G9 previsão | pendente | | |
| 11 | G teste de carga de aceite | pendente | | |
| 12 | Reavaliação dos portões | pendente | | |
| — | G8 LGPD (parte de código, em paralelo) | pendente | | |

## Bloqueios

| Item | Motivo | Quem resolve |
|---|---|---|
| 1 (G2) | Não há projeto de preview na Vercel, branch do Supabase, Upstash de teste nem chaves de teste do Stripe/Anthropic neste ambiente. Criar uma branch do Supabase gera cobrança na conta da pessoa | Fundador (ver `PENDENCIAS_HUMANAS.md`) |

## Decisões tomadas

- O prompt manda ler `avaliacao_comercial/07_plano_agentes/` e `08_escala_1000_5000/`. No repositório, o plano dos agentes está em `avaliacao_comercial/plano_agentes/` (mesmo conteúdo da pasta `07_plano_agentes/` do zip). **A pasta `08_escala_1000_5000/` (plano_escala_1000_5000.md e modelo_escala.py) não existe no repositório nem no pacote gerado nesta sessão.** As cotas por plano (seção 5.1 dela) serão definidas a partir de `plano_integrado.md` e `financeiro_margens_e_unit_economics.md`, e marcadas como decisão provisória.
- Ambiente de teste substituto, enquanto o G2 não existe: Postgres 16 local com os papéis do Supabase (`scripts/testar_migracoes.sh`), Redis local (`redis-server`) e IA simulada (`auditoria_100usuarios/servidor_stub.py`). Isso prova o código, não o ambiente real; cada evidência diz qual dos dois foi usado.
- `ruff check .` falhava em 3 roteiros de análise commitados antes (`avaliacao_comercial/plano_agentes/*.py`, `visual/gerar_graficos.py`). Corrigido com exceções de estilo só para esses roteiros e 1 correção de sintaxe compatível com Python 3.10.

## Divergências entre documento e código

| Documento | Diz | Código | Vale |
|---|---|---|---|
| Prompt, item 0 | Remover `/api/report` | Existia em `src/rotas/analises.py:318`, já com reserva de cota | Removida |
| `cto_plano_tecnico.md` | Chave em `src/ingest.py:1030` | O dedup do ingest já usava (id_pedido, sku); o erro estava na restrição do banco e no upsert de `src/historico.py` | Corrigido no banco e no upsert |

## Ferramentas ausentes

- `graphify` não está instalado neste container: `graphify update .` não foi rodado depois das mudanças (regra do CLAUDE.md).
