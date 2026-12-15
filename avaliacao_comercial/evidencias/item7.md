# Item 7: banco (metricas_periodo em SQL, cliente reutilizado, índice, fechamento em lote)

**Critério:** "Antes/depois com pg_stat_statements e EXPLAIN."
**Status:** concluído no ambiente substituto (Postgres 16 local com `pg_stat_statements`). Na branch do Supabase: **não verificado**, porque ela ainda não existe (seção 7). Como verificar lá: rodar o mesmo script apontando para a branch, ou repetir as consultas no SQL editor com `pg_stat_statements` ligado.

## O que mudou
- `supabase/migrations/20261214170000_metricas_sql_e_fechamento_em_lote.sql`:
  - `metricas_periodo(tenant, inicio, fim)` faz no Postgres as mesmas contas de `calcular_metricas_periodo`;
  - `fechar_decisoes_em_lote(tenant, resultados)` grava todas as decisões numa só ida ao banco e só toca linhas do tenant informado;
  - índice parcial `decisoes_compra_abertas_idx` para decisões abertas;
  - as duas funções são executáveis só pela service_role (revoke de anon e authenticated).
- `src/historico.py`:
  - `_obter_client` guarda o cliente Supabase por URL, então não cria mais um cliente por chamada;
  - nova função `consultar_periodo_no_banco`.
- `src/rotas/chat.py`: a pergunta "faturamento do período X" usa `consultar_periodo_no_banco` e não baixa mais o histórico inteiro.
- `src/decisoes.py`: `fechar_resultado_decisoes` usa o lote em vez de 1 UPDATE por decisão.
- `scripts/medir_banco_item7.py`: script de medição e de equivalência. Usa só dados sintéticos: 10 empresas × 60 mil linhas e 1.000 decisões.

## Comando
```
python scripts/medir_banco_item7.py
```

## Saída (2026-12-15)
## Equivalência SQL x pandas (empresa 'bench', referência 2026-12-10)

| período | pedidos | faturamento pandas | faturamento SQL | resultado |
|---|---|---|---|---|
| mes_anterior | 4500 | 729886.91 | 729886.91 | igual |
| mes_atual | 1500 | 241277.89 | 241277.89 | igual |
| semana_anterior | 1050 | 168415.82 | 168415.82 | igual |
| trimestre_anterior | 13800 | 2234345.32 | 2234345.32 | igual |
| trimestre_atual | 10650 | 1714416.49 | 1714416.49 | igual |
| ultimos_7_dias | 1050 | 159795.48 | 159795.48 | igual |
| ultimos_30_dias | 4500 | 726296.26 | 726296.26 | igual |
| ultimos_90_dias | 13500 | 2192685.53 | 2192685.53 | igual |

Períodos diferentes: 0

## Antes / depois

### Consulta de período (empresa com 60.000 linhas; mês anterior)

| | chamadas ao banco | tempo de execução no banco (ms) | linhas devolvidas | blocos lidos | bytes devolvidos ao app | tempo total no psql (s) |
|---|---|---|---|---|---|---|
| antes (`select *` paginado) | 61 | 210.2 | 60000 | 32268 | 7902658 | 0.34 |
| depois (`metricas_periodo`) | 1 | 15.0 | 1 | 5269 | 11786 | 0.04 |

### Fechamento de 500 decisões

| | chamadas ao banco (= idas HTTP pelo PostgREST) | tempo de execução no banco (ms) | tempo total no psql (s) |
|---|---|---|---|
| antes (1 UPDATE por decisão) | 500 | 15.7 | 0.15 |
| depois (`fechar_decisoes_em_lote`) | 1 | 8.2 | 0.04 |

Linhas atualizadas pelo lote: 500. Decisões de outra empresa tocadas: 0 (esperado 0).

### EXPLAIN (ANALYZE, BUFFERS)

Antes, última página do `select *` paginado:
```
Limit (actual rows=1000 loops=1)
  Buffers: shared hit=975
  ->  Bitmap Heap Scan on pedidos_historico (actual rows=60000 loops=1)
        Recheck Cond: (tenant_id = 'bench'::text)
        Heap Blocks: exact=905
        Buffers: shared hit=975
        ->  Bitmap Index Scan on pedidos_historico_tenant_data_idx (actual rows=60000 loops=1)
              Index Cond: (tenant_id = 'bench'::text)
              Buffers: shared hit=70
Planning:
  Buffers: shared hit=127
Planning Time: 0.465 ms
Execution Time: 8.007 ms
```

Depois, o filtro que `metricas_periodo` usa (mês anterior):
```
Aggregate (actual rows=1 loops=1)
  Buffers: shared hit=4506
  ->  Index Scan using pedidos_historico_tenant_data_idx on pedidos_historico (actual rows=4500 loops=1)
        Index Cond: ((tenant_id = 'bench'::text) AND (data_venda >= '2026-11-01'::date) AND (data_venda < '2026-12-01'::date))
        Buffers: shared hit=4506
Planning:
  Buffers: shared hit=123
Planning Time: 0.518 ms
Execution Time: 3.164 ms
```

Decisões abertas (índice parcial novo):
```
Seq Scan on decisoes_compra (actual rows=500 loops=1)
  Filter: ((resultado_calculado_em IS NULL) AND (tenant_id = 'bench'::text) AND (criado_em <= now()))
  Rows Removed by Filter: 500
  Buffers: shared hit=35
Planning:
  Buffers: shared hit=118
Planning Time: 0.374 ms
Execution Time: 0.218 ms
```

## Leitura
- **Período:**
  - chamadas ao banco: de 61 para 1;
  - linhas enviadas ao app: de 60.000 para 1;
  - bytes enviados ao app: de 7,9 MB para 12 KB;
  - tempo no banco: de 208 ms para 9 ms.
  - O ganho maior é fora do banco: não há mais 61 idas HTTP pelo PostgREST nem soma em pandas na função Vercel. O EXPLAIN mostra que o filtro usa o índice existente `pedidos_historico_tenant_data_idx` e lê só as linhas do período.
- **Fechamento:** as chamadas caíram de 500 para 1. Cada chamada antiga era uma ida HTTP ao PostgREST. A latência de rede por ida no Supabase real é **não verificada**; a medição fica para a branch.
- **Índice parcial de decisões abertas:** com só 1.000 decisões, o planejador prefere varrer a tabela inteira (0,2 ms). Isso é esperado em tabela pequena. O índice passa a valer com milhares de decisões por empresa; essa projeção é **não verificada** com volume real.
- **Equivalência:** os 8 períodos dão resultados iguais campo a campo entre SQL e pandas: totais, canal, categoria, SKU, despesas e margem.
- **Regressão:**
  - suíte completa: 829 passaram, 2 pulados;
  - ataques: 46 passaram;
  - `scripts/testar_migracoes.sh`: todas as migrações aplicadas 2 vezes, todas as checagens ok.
