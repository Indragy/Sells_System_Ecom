# Item 4 (C/G3): cobrança

Data: 2026-12-14. Ambiente: **substituto**. Webhooks assinados exatamente como o Stripe assina e conferidos pela biblioteca oficial `stripe`; banco falso em memória nos testes de rota e Postgres 16 local para as migrações. **Não foi exercitado no Stripe em modo teste**: falta a chave de teste (seção 7).

## O que já existia (antes deste item)

Assinatura do webhook conferida antes de ler o corpo; ordem dos eventos (evento atrasado não reativa assinatura cancelada); inadimplente e cancelado recebem 402; cache de 30 s limpo pelo webhook.

## O que mudou

- `supabase/migrations/20261214150000_cobranca_eventos_e_plano.sql`: tabela `eventos_stripe` (chave = id do evento, só inserção, RLS ligado, sem privilégio para anon/authenticated); colunas `assinaturas.plano` e `assinaturas.inadimplente_desde`.
- `src/assinatura.py`:
  - **Idempotência**: evento com id já aplicado é ignorado (`webhook_repetido_ignorado`); depois de aplicar, o id entra em `eventos_stripe`.
  - **Plano no banco, só pelo webhook**: `plano` gravado a partir do price (`ALFRED_PLANO_POR_PRICE`); price desconhecido vira Recruta (falha fechada). `plano_efetivo()` lê do banco; `orcamento_ia.plano_da_conta` passou a usar ele.
  - **Inadimplência**: bloqueada na hora (402 `pagamento_pendente`); `inadimplente_desde` marca o primeiro evento e não reinicia; passados 5 dias, acesso volta como **Recruta** (`rebaixada_recruta`), sem apagar nada; pagou, volta ao plano e limpa a data.
  - **Reconciliação diária**: `reconciliar()` confere cada assinatura com o Stripe, corrige o que divergir e devolve o resumo. Rota interna `GET /api/interno/reconciliar-assinaturas`, exige `Authorization: Bearer <CRON_SECRET>` (segredo com 32+ caracteres; sem ele, 401).

## Critério "pronto quando"

```
python -m pytest -p no:cacheprovider tests/test_assinatura.py -v
```
`43 passed`. Os que provam o critério:

| Critério | Teste | Resultado |
|---|---|---|
| Inadimplente bloqueado em < 1 min | `test_inadimplente_bloqueado_na_hora_e_rebaixado_para_recruta_depois_de_5_dias` (mede o tempo entre o webhook e o 402) e `test_fatura_recusada_marca_como_inadimplente` | PASSOU (bloqueio na requisição seguinte ao webhook; nas outras instâncias, até 30 s pelo cache) |
| Webhook repetido não duplica | `test_webhook_repetido_nao_reaplica_e_fica_registrado_uma_vez`, `test_mesmo_webhook_duas_vezes_e_idempotente`; no Postgres: `scripts/testar_migracoes.sh` → "eventos_stripe idempotente e só inserção: ok" | PASSOU |
| Reconciliação limpa | `test_reconciliacao_corrige_divergencia_e_relata`: sem divergência → `{"conferidas": 1, "corrigidas": 0, ...}`; webhook perdido → corrige 1 e relata; rodada seguinte → 0 | PASSOU |
| Plano do banco, só pelo webhook | `test_plano_vem_do_banco_gravado_pelo_webhook`, `test_price_desconhecido_vira_recruta` | PASSOU |
| Rota de reconciliação fechada sem segredo | `test_rota_de_reconciliacao_exige_o_segredo` | PASSOU |

## O que falta (seção 7)

- Rodar o roteiro no Stripe em modo teste (teste grátis, upgrade, cancelamento, cartão recusado `4000 0000 0000 0341`, reenvio do mesmo evento pelo painel) e guardar os IDs dos eventos aqui.
- No Stripe, configurar a régua de cobrança para marcar a assinatura como **não paga (unpaid)** depois das tentativas, e não cancelar: assim a carência de 5 dias e o rebaixamento para Recruta valem. Se o Stripe cancelar, a conta fica bloqueada como "cancelada" (mais restritivo, não mais permissivo).
- Agendar a reconciliação diária na Vercel (Schedules) chamando a rota com `CRON_SECRET`; precisa do projeto de preview (G2) para verificar.
- Configurar `ALFRED_PLANO_POR_PRICE` com os price ids de cada plano. Sem isso, todo assinante cai no Recruta (falha fechada).
