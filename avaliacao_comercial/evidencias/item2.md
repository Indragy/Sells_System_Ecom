# Item 2 (G1): isolamento entre empresas

Data: 14/12/2026. **Status: PARCIAL.** O código e o banco estão prontos e provados num Postgres 16 local com os
papéis e as funções de auth do Supabase. O critério do prompt ("os 47 ataques passam contra o banco da branch")
**não foi cumprido**, porque não existe branch do Supabase neste ambiente (item 1 / G2, seção 7).

## O que mudou

| Mudança | Arquivo |
|---|---|
| Política RLS `empresa_isolada` nas 6 tabelas com dado de cliente: o tenant vem de `app_metadata.tenant_id` ou do `sub` do JWT; **nunca `user_metadata`**; sem tenant, nenhuma linha. Nenhum privilégio novo é concedido (anon e authenticated continuam sem acesso) | `supabase/migrations/20261214130000_rls_por_empresa.sql` |
| Teste da segunda barreira no Postgres real: mesmo concedendo SELECT/INSERT ao papel authenticated, A só vê A; `user_metadata` falso não abre B; `app_metadata` define o tenant; JWT sem tenant vê 0; gravar em nome de B é recusado | `scripts/testar_migracoes.sh` (roda no CI) |
| Teste que varre todas as rotas: nenhuma recebe tenant/empresa/usuário por parâmetro, e todo `tenant_id=` e `.eq("tenant_id", …)` em `src/rotas/` usa `usuario.tenant_id` | `tests/test_isolamento_rotas.py` |
| A suíte de ataques da auditoria passa a rodar no CI | `.github/workflows/ci.yml` |

## Resultados

```
$ bash scripts/testar_migracoes.sh
rodada 1: 8 migrações aplicadas sem erro
rodada 2: 8 migrações aplicadas sem erro
gravação de exemplo em todas as tabelas: ok
RLS por empresa (segunda barreira): ok
assinaturas (RLS ligado)
chat_logs (RLS ligado)
dados_empresa (RLS ligado)
decisoes_compra (RLS ligado)
pedidos_historico (RLS ligado)
snapshots_importacao (RLS ligado)

$ python -m pytest -q auditoria_100usuarios/test_ataques.py
46 passed in 7.60s

$ python -m pytest -q
772 passed, 1 skipped, 1 warning in 67.89s (0:01:07)
```

A suíte de ataques tem 46 casos agora (eram 47): o caso de `/api/report` saiu junto com a rota (item 0).

## Divergência documento x código

O prompt pede RLS "lendo app_metadata". O código usa como tenant o id do usuário (`src/auth.py:137`,
`tenant_id=id_usuario`), que é o `sub` do JWT. A política aceita os dois, nesta ordem: `app_metadata.tenant_id`
(para empresas com vários usuários no futuro) e, se ausente, o `sub`. Os dois são assinados pelo Supabase e o
usuário não consegue alterá-los.

## O que falta para fechar o G1 (seção 7)

1. Criar a branch do Supabase e aplicar as migrações nela.
2. Rodar `python eval/fase2/isolamento_supabase.py --confirmo-branch <ref>` e a suíte de ataques contra o preview.
3. Critério: 0 falhas, e `anon`/`authenticated` negados nas tabelas via PostgREST real.
