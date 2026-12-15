# Item 9 (F): alertas no Sentry

**Critério:** alertas para custo de IA > 10% da receita, 5xx, idade da fila e falha de webhook. "Um alerta disparou num teste."
**Status:** concluído no ambiente substituto, com um SDK do Sentry falso em memória.
- O disparo num projeto Sentry real: **não verificado**, porque não há `SENTRY_DSN` de teste (seção 7).
- Como verificar: definir `SENTRY_DSN` no preview e chamar `/api/interno/verificar-alertas` com um resumo que dispare o alerta.
- As regras de notificação (e-mail/Slack por nome de evento) são configuradas no painel do Sentry por uma pessoa (seção 7).

| Alerta | Origem | Evento no Sentry |
|---|---|---|
| Custo de IA > 10% da receita do mês | `src/alertas.py` + função SQL `resumo_alertas()` (migração `20261215110000`). A receita é contada pelas assinaturas `active` × preço do plano. Custo sem receita também alerta. | `alerta_custo_ia` |
| 5xx | `protecao.py` (já existia) | exceção capturada (`erro_inesperado`) |
| Fila atrasada | job `pendente` há mais de `ALFRED_ALERTA_FILA_MIN` minutos (padrão 5) | `alerta_fila_atrasada` |
| Falha no webhook | `rotas/conta.py` (já existia) | exceção capturada (`webhook_stripe_falhou`) |
| Monitor cego | `resumo_alertas` falhou ou Supabase ausente | `alerta_verificacao_falhou` |

A rota `GET /api/interno/verificar-alertas` exige `CRON_SECRET` e deve ser agendada a cada 5 minutos (seção 7).

## Comando e saída (2026-12-15)
```
python -m pytest -q -p no:cacheprovider tests/test_alertas.py -v
tests/test_alertas.py::test_alerta_custo_de_ia_acima_de_10_por_cento_da_receita PASSED
tests/test_alertas.py::test_custo_de_ia_dentro_do_limite_nao_alerta PASSED
tests/test_alertas.py::test_custo_sem_receita_alerta PASSED
tests/test_alertas.py::test_alerta_fila_atrasada PASSED
tests/test_alertas.py::test_verificacao_que_nao_le_os_numeros_tambem_alerta PASSED
tests/test_alertas.py::test_rota_de_alertas_exige_cron_e_dispara PASSED
tests/test_alertas.py::test_alerta_de_5xx PASSED
tests/test_alertas.py::test_alerta_de_falha_no_webhook PASSED
8 passed
```
- Exemplo do alerta de custo: 10 assinaturas Cabo dão R$ 590 de receita. Um custo de US$ 12 × 5,50 = R$ 66 é 11,2% da receita, e o alerta disparou (`fracao: 0.1119`).
- `scripts/testar_migracoes.sh`: "resumo_alertas: ok" (14 migrações × 2).
- Suíte completa: 839 passaram, 2 pulados.
