# Item 0: correções iniciais

Data: 14/12/2026. Branch `feat/alfred-pronto`. Ambiente: container local, 1 processo uvicorn, IA simulada
(`auditoria_100usuarios/servidor_stub.py`, 6 s por chamada), planilhas fictícias (`gerar_planilhas.py`, tamanho "pequeno").

## O que mudou

| Mudança | Arquivos |
|---|---|
| Rotas pesadas de `async def` para `def` (o FastAPI roda cada pedido numa thread): chat, backtest, backtest-comparativo, exportar, decisões e fechamento de decisões. Uploads lidos com `UploadFile.file.read()` | `src/rotas/chat.py`, `src/rotas/analises.py`, `src/rotas/historico.py` |
| Webhook do Stripe continua `async` (lê o corpo cru), mas processa numa thread (`run_in_threadpool`) | `src/rotas/conta.py` |
| Chave de `pedidos_historico` passa a ser `(tenant_id, id_pedido, sku)`; upsert e contagem de novas/atualizadas por (pedido, SKU); mesma chave repetida no lote fica com a última | `supabase/migrations/20261214120000_pedidos_chave_com_sku.sql`, `src/historico.py` |
| `/api/report` removida (chamava a IA fora do fluxo do chat) | `src/rotas/analises.py`, `src/protecao.py`, testes |

## Critério 1: p95 com 10 usuários ≤ 2× p95 com 1 usuário

Comando (o mesmo para "antes", num worktree do commit anterior, e "depois"):

```bash
STUB_LATENCIA_S=6 PORTA=8032 python auditoria_100usuarios/servidor_stub.py &
python auditoria_100usuarios/carga.py --usuarios 1  --tamanho pequeno --url http://127.0.0.1:8032 --pid <pid>
python auditoria_100usuarios/carga.py --usuarios 10 --tamanho pequeno --url http://127.0.0.1:8032 --pid <pid>
```

Saída:

```
antes usuarios=1 {"usuarios": 1, "tamanho": "pequeno", "ok": 1, "erro_pct": 0.0, "status": {"200": 1}, "p50_s": 6.26, "p95_s": 6.26, "p99_s": 6.26, "max_s": 6.26, "media_s": 6.26, "acima_de_60s": 0, "duracao_total_s": 6.3, "cpu_pct_max": 44.0, "rss_mb_max": 168.0, "exemplos_erro": []}
antes usuarios=10 {"usuarios": 10, "tamanho": "pequeno", "ok": 10, "erro_pct": 0.0, "status": {"200": 10}, "p50_s": 61.68, "p95_s": 61.7, "p99_s": 61.7, "max_s": 61.7, "media_s": 61.69, "acima_de_60s": 10, "duracao_total_s": 61.7, "cpu_pct_max": 36.0, "rss_mb_max": 172.0, "exemplos_erro": []}
depois usuarios=1 {"usuarios": 1, "tamanho": "pequeno", "ok": 1, "erro_pct": 0.0, "status": {"200": 1}, "p50_s": 6.23, "p95_s": 6.23, "p99_s": 6.23, "max_s": 6.23, "media_s": 6.23, "acima_de_60s": 0, "duracao_total_s": 6.2, "cpu_pct_max": 38.0, "rss_mb_max": 167.0, "exemplos_erro": []}
depois usuarios=10 {"usuarios": 10, "tamanho": "pequeno", "ok": 10, "erro_pct": 0.0, "status": {"200": 10}, "p50_s": 9.0, "p95_s": 9.01, "p99_s": 9.01, "max_s": 9.01, "media_s": 9.0, "acima_de_60s": 0, "duracao_total_s": 9.0, "cpu_pct_max": 130.0, "rss_mb_max": 190.0, "exemplos_erro": []}
```

| | 1 usuário p95 | 10 usuários p95 | Razão | Critério (≤ 2×) |
|---|---|---|---|---|
| Antes | 6,26 s | 61,70 s | 9,9× | falha |
| Depois | 6,23 s | 9,01 s | 1,45× | **passa** (9,01 ≤ 12,46) |

## Critério 2: pedido com 3 SKUs grava 3 linhas

- `tests/test_historico.py::test_pedido_com_3_skus_grava_3_linhas_e_reenvio_nao_duplica`: falhava antes (o banco falso agora recusa chave repetida no lote, como o Postgres), passa depois.
- Postgres 16 real (`scripts/testar_migracoes.sh`): todas as migrações aplicadas 2 vezes sem erro; pedido P9 com 3 SKUs grava 3 linhas e o reenvio do mesmo (pedido, SKU) atualiza em vez de duplicar.

```
rodada 1: 7 migrações aplicadas sem erro
rodada 2: 7 migrações aplicadas sem erro
gravação de exemplo em todas as tabelas: ok
assinaturas (RLS ligado)
chat_logs (RLS ligado)
dados_empresa (RLS ligado)
decisoes_compra (RLS ligado)
pedidos_historico (RLS ligado)
snapshots_importacao (RLS ligado)
```

## Critério 3: teste cobrindo os dois

- `tests/test_concorrencia_rotas.py`: 4 pedidos simultâneos de chat com cálculo de 0,6 s. **Antes: falha** (2,79 s, em fila). **Depois: passa** (~0,7 s). Também confere que nenhuma rota pesada é `async`.
- Suíte inteira: `770 passed, 1 skipped, 1 warning in 65.70s (0:01:05)`. `ruff check .` e `ruff format --check src api` sem erro.

## Observações

- Medido numa máquina local, não na Vercel. Na Vercel (Fluid) o ganho depende de a instância aceitar vários pedidos ao mesmo tempo, o que só se confirma no preview (G2).
- A migração não apaga dado: só troca a restrição. Em produção, rodar só depois de testar na branch do Supabase (seção 7).
