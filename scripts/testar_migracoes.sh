#!/usr/bin/env bash
# Aplica TODAS as migrações em ordem num Postgres vazio (instalação do zero)
# e de novo (idempotência). Uso: scripts/testar_migracoes.sh "postgresql://..."
# Sem argumento, sobe um Postgres temporário local (precisa de initdb/pg_ctl).
set -euo pipefail
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
URL="${1:-}"
if [ -z "$URL" ]; then
  BIN="$(ls -d /usr/lib/postgresql/*/bin 2>/dev/null | sort -V | tail -1)"
  DIR="$(mktemp -d)"
  COMO=()
  if [ "$(id -u)" = "0" ]; then chown postgres "$DIR"; COMO=(runuser -u postgres --); fi  # initdb recusa root
  "${COMO[@]}" "$BIN/initdb" -D "$DIR/dados" -U postgres -A trust >/dev/null
  "${COMO[@]}" "$BIN/pg_ctl" -D "$DIR/dados" -o "-k $DIR -p 54329 -c listen_addresses=''" -l "$DIR/log" start >/dev/null
  trap '"${COMO[@]}" "$BIN/pg_ctl" -D "$DIR/dados" stop -m fast >/dev/null; rm -rf "$DIR"' EXIT
  URL="postgresql://postgres@/postgres?host=$DIR&port=54329"
fi
# Papéis que o Supabase já tem (num Postgres puro, criados aqui).
psql "$URL" -q -v ON_ERROR_STOP=1 -c "do \$\$ begin
  if not exists (select from pg_roles where rolname='anon') then create role anon; end if;
  if not exists (select from pg_roles where rolname='authenticated') then create role authenticated; end if;
end \$\$;"
for rodada in 1 2; do
  for arquivo in "$RAIZ"/supabase/migrations/*.sql; do
    psql "$URL" -q -v ON_ERROR_STOP=1 -f "$arquivo" >/dev/null
  done
  echo "rodada $rodada: $(ls "$RAIZ"/supabase/migrations/*.sql | wc -l) migrações aplicadas sem erro"
done
# Gravação de exemplo com as colunas que o código usa (src/historico.py,
# chat_logs.py, decisoes.py, assinatura.py) — falha se faltar coluna.
psql "$URL" -q -v ON_ERROR_STOP=1 <<'SQL'
insert into public.pedidos_historico (tenant_id, id_pedido, data_venda, canal, sku, produto, categoria, quantidade,
  preco_unitario, preco_total, status_pedido, status_normalizado, custo_unitario_estimado, custo_total_estimado, atualizado_em)
values ('t1', 'P1', '2026-10-01', 'Shopee', 'A', 'Fone', 'Geral', 2, 50, 100, 'Entregue', 'entregue', 20, 40, now())
on conflict (tenant_id, id_pedido, sku) do update set quantidade = excluded.quantidade;
insert into public.pedidos_historico (tenant_id, id_pedido, data_venda, sku, quantidade, preco_unitario)
values ('t2', 'P1', '2026-10-01', 'A', 1, 10);  -- mesmo pedido em outra empresa: permitido
-- Pedido com 3 SKUs grava 3 linhas; reenviar o mesmo (pedido, SKU) atualiza, não duplica.
insert into public.pedidos_historico (tenant_id, id_pedido, data_venda, sku, quantidade, preco_unitario)
values ('t3', 'P9', '2026-10-01', 'A', 1, 10), ('t3', 'P9', '2026-10-01', 'B', 2, 20), ('t3', 'P9', '2026-10-01', 'C', 3, 30)
on conflict (tenant_id, id_pedido, sku) do update set quantidade = excluded.quantidade;
insert into public.pedidos_historico (tenant_id, id_pedido, data_venda, sku, quantidade, preco_unitario)
values ('t3', 'P9', '2026-10-01', 'A', 5, 10)
on conflict (tenant_id, id_pedido, sku) do update set quantidade = excluded.quantidade;
do $$ begin
  if (select count(*) from public.pedidos_historico where tenant_id = 't3' and id_pedido = 'P9') <> 3 then
    raise exception 'pedido com 3 SKUs deveria ter 3 linhas';
  end if;
end $$;
insert into public.snapshots_importacao (tenant_id, linhas_recebidas, linhas_novas, linhas_atualizadas, linhas_invalidas)
values ('t1', 1, 1, 0, 0);
insert into public.chat_logs (tenant_id, modo, gerou_documentos, periodo_historico_solicitado, teve_analise_contexto)
values ('t1', 'mock', true, null, true);
insert into public.decisoes_compra (tenant_id, analise_id, versao_codigo, versao_metodo_previsao, sku, categoria, canal,
  deposito, estoque_atual, previsao_demanda_diaria, cobertura_dias, lead_time_dias, fornecedor_sugerido,
  quantidade_sugerida, urgencia, fatores_previsao, decisao, quantidade_final, fornecedor_final, motivo, comentario, decidido_por)
values ('t1', 'a1', 'v', 'robusta', 'A', 'Geral', 'Shopee', 'Central', 10, 5, 2, 15, 'F1', 90, 'Crítico',
  '{"demanda_base": 5}', 'aceitou', 90, 'F1', null, null, 'comprador');
update public.decisoes_compra set resultado_calculado_em = now(), resultado_vendeu_qtd = 80, resultado_rompeu = false,
  resultado_sobrou_qtd = 10 where tenant_id = 't1';
insert into public.assinaturas (tenant_id, stripe_customer_id, stripe_subscription_id, status, price_id,
  periodo_atual_fim, cancelar_no_fim_do_periodo, atualizado_em, ultimo_evento_em)
values ('t1', 'cus_x', 'sub_x', 'active', 'price_x', now(), false, now(), 1700000000)
on conflict (tenant_id) do update set status = excluded.status;
SQL
echo "gravação de exemplo em todas as tabelas: ok"
psql "$URL" -At -c "select table_name || ' (RLS ' || case when c.relrowsecurity then 'ligado' else 'DESLIGADO' end || ')'
  from information_schema.tables t join pg_class c on c.relname = t.table_name
  where t.table_schema='public' order by 1"
