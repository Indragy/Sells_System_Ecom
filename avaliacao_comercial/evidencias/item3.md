# Item 3 (B/G4): orçamento de IA por conta

Data: 2026-12-14. Ambiente: **substituto** (Redis local `redis-server` atrás de um servidor que fala o protocolo REST do Upstash, `tests/redis_local.py`; Postgres 16 local). Não é o Upstash nem o Supabase de teste (G2 bloqueado, ver PROGRESSO.md).

## O que mudou

- `src/orcamento_ia.py` (novo): plano da conta, teto mensal, cotas, travas, disjuntor, acerto do custo real e gravação em `ia_uso`. Reserva e conferência num único script Lua (atômico).
- `src/rotas/chat.py`: `chat()` virou a porta: recusa mensagem > 4.000 caracteres (413), autoriza (429 com o motivo quando a trava ou a cota barra), chama `_responder` (o corpo antigo) e, no `finally`, troca a reserva pelo custo real, solta as travas e grava `ia_uso`.
- `src/ai_report.py`: `gerar_resposta_chat` recebe `modelo` (Haiku quando a conta passou dos 100%), `motivo_sem_ia` (texto certo para cada bloqueio) e `teto_custo_usd` (para antes de uma rodada de ferramenta que passaria da reserva da mensagem).
- `src/config_ia.py`: `MODELO_ECONOMICO` (claude-haiku-5-5; preço já estava na tabela).
- `supabase/migrations/20261214140000_ia_uso.sql`: tabela `ia_uso`, só inserção (gatilho recusa UPDATE/DELETE), RLS ligado, sem privilégio para anon/authenticated, sem conteúdo de mensagem.
- CI: instala `redis-server` e falha se o teste do Redis for pulado.
- `src/cota_ia.py` (teto diário antigo) não é mais usado pela rota de chat; ficou com seus testes e sai numa limpeza futura.

## Regras implementadas

| Regra | Onde |
|---|---|
| Teto do mês = 20% do preço (Recruta: R$ 1), nunca ultrapassado | `orcamento_mensal_brl`, script Lua |
| 0–80%: modelo principal; 80–100%: principal + aviso; >100%: só Haiku até o teto; no teto: só as contas | `autorizar` ("100%" = teto / 1,25) |
| Cotas por plano: mensagens/dia, análises/dia, mensagens/minuto | `PLANOS` (decisão provisória) |
| 1 chat e 1 análise ao mesmo tempo por conta | travas `SET NX EX 120` + soltura por comparação |
| Disjuntor global (US$/dia somando todas as contas) e chave `ALFRED_IA_DESLIGADA=1` | `autorizar` |
| Sem Redis (ou Redis fora do ar), nenhuma chamada de IA | `_executar` levanta `RedisIndisponivel` → `sem_redis` |
| Custo desconhecido (modelo fora da tabela) conta a reserva inteira | `encerrar` |
| Cada uso vira uma linha em `ia_uso` | `registrar_uso` |

## Critério "pronto quando"

### 1. Sem Redis, nenhuma chamada de IA sai: PASSOU

```
python -m pytest -p no:cacheprovider tests/test_orcamento_ia.py tests/test_concorrencia_rotas.py -v -rs
```
Saída (resumo): `30 passed, 1 skipped` (o pulado é a variante "memória" de um teste que só faz sentido com Redis). Destaques:

```
test_sem_redis_e_fora_do_modo_local_a_ia_nao_e_chamada PASSED
test_redis_fora_do_ar_bloqueia_a_ia[redis] PASSED
test_rota_de_chat_sem_redis_nao_chama_a_ia PASSED      <- rota inteira, chave da IA presente, 0 chamadas
test_cota_de_mensagens_por_dia[redis] PASSED
test_limite_por_minuto[redis] PASSED
test_cota_de_analises_por_dia[redis] PASSED
test_um_chat_e_uma_analise_por_vez_por_conta[redis] PASSED
test_faixas_80_100_e_teto[redis] PASSED
test_disjuntor_global[redis] PASSED
test_reservas_simultaneas_nao_passam_do_teto[redis] PASSED   <- 40 reservas simultâneas, total <= teto
test_estresse_um_mes_de_uso_fica_dentro_de_20_por_cento_do_preco[redis] PASSED
test_rodadas_de_ferramenta_param_no_teto_da_mensagem PASSED
test_mesma_conta_tem_um_chat_por_vez PASSED              <- 4 pedidos simultâneos da mesma conta: 1x200, 3x429
```

### 2. Teste de estresse mostra gasto ≤ 20% do preço: PASSOU (custos simulados)

```
python scripts/estresse_orcamento_ia.py
```
Cada plano usado sem parar por 5 "abas" da mesma conta ao mesmo tempo, contra o Redis local; custo real de cada mensagem sorteado entre 30% e 100% da reserva.

```
câmbio 5.50 BRL/USD; reserva por mensagem: claude-sonnet-5 US$ 0.0800, claude-haiku-5-5 US$ 0.0040
| plano | preço R$ | teto 20% R$ | gasto R$ | % do preço | msgs principal | msgs Haiku | motivo do bloqueio |
|---|---|---|---|---|---|---|---|
| recruta | 0.00 | 1.00 | 1.00 | — | 2 | 37 | orcamento_esgotado |
| cabo | 59.00 | 11.80 | 11.79 | 20.0% | 34 | 179 | orcamento_esgotado |
| essencial | 147.00 | 29.40 | 29.39 | 20.0% | 78 | 425 | orcamento_esgotado |
| pro_start | 297.00 | 59.40 | 59.38 | 20.0% | 158 | 850 | orcamento_esgotado |
| pro | 497.00 | 99.40 | 63.43 | 12.8% | 220 | 24 | disjuntor_global |
```
O plano Pro parou no disjuntor global (US$ 30/dia somando todas as contas do teste, todas no mesmo dia), o que também mostra o disjuntor funcionando.

### 3. Custo medido por mensagem registrado: PARCIAL

- O registro existe e foi testado: cada mensagem grava tokens e custo em `ia_uso` (`test_uso_vai_para_a_tabela_ia_uso`) e devolve `uso_ia` na resposta; a tabela só aceita inserção (`scripts/testar_migracoes.sh`: "ia_uso só inserção: ok").
- **Custo real por mensagem: não verificado.** Precisa de uma chave de teste da Anthropic com limite de gasto (seção 7). Como verificar: com a chave no ambiente, rodar 20 mensagens reais (10 sem planilha, 10 com) e somar `custo_usd` de `ia_uso`; comparar com a reserva de US$ 0,08 (Sonnet) e US$ 0,004 (Haiku).
- Preços usados (fonte: tabela da skill claude-api, cache de 2026-11-03, igual a `src/config_ia.py`): claude-sonnet-5 US$ 2 / US$ 10 por milhão de tokens; claude-haiku-5-5 US$ 0,10 / US$ 0,50. Câmbio padrão R$ 5,50 (`ALFRED_CAMBIO_USD_BRL`), **não verificado**: ajustar pelo câmbio do dia.

## Suíte completa

```
python -m pytest -q -p no:cacheprovider                 -> 800 passed, 2 skipped
python -m pytest -q auditoria_100usuarios/test_ataques.py -> 46 passed
bash scripts/testar_migracoes.sh                          -> 9 migrações x2 sem erro; RLS ok; ia_uso só inserção ok
ruff check . ; ruff format --check src api                -> ok
```

## Riscos que ficam

- Estouro de uma única chamada: se a primeira chamada de uma mensagem tiver entrada muito maior que 25 mil tokens, o custo real passa da reserva; o teto da mensagem só corta da segunda rodada em diante. O contador do mês recebe o custo real, então a conta é bloqueada logo depois. Medir com a chave de teste.
- As cotas por plano são provisórias (a pasta `08_escala_1000_5000/` não está no repositório).
