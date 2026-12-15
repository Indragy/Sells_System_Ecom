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
# Funções de auth que o Supabase já tem (auth.jwt() e auth.uid() leem as claims do
# JWT que o PostgREST põe em request.jwt.claims). Num Postgres puro, criadas aqui.
psql "$URL" -q -v ON_ERROR_STOP=1 <<'SQL'
create schema if not exists auth;
create or replace function auth.jwt() returns jsonb language sql stable as
  $$ select coalesce(nullif(current_setting('request.jwt.claims', true), ''), '{}')::jsonb $$;
create or replace function auth.uid() returns uuid language sql stable as
  $$ select nullif(auth.jwt() ->> 'sub', '')::uuid $$;
grant usage on schema auth to anon, authenticated;
SQL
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
# RLS como segunda barreira (item 2 / G1): mesmo se alguém conceder SELECT ao
# papel authenticated, cada JWT só vê o próprio tenant; user_metadata não vale;
# sem tenant no JWT, nada. Tudo dentro de uma transação desfeita no fim.
psql "$URL" -q -v ON_ERROR_STOP=1 <<'SQL'
begin;
insert into public.dados_empresa (tenant_id, chave, valor) values
  ('11111111-1111-1111-1111-111111111111', 'k', '{}'), ('22222222-2222-2222-2222-222222222222', 'k', '{}');
insert into public.pedidos_historico (tenant_id, id_pedido, data_venda, sku, quantidade, preco_unitario) values
  ('11111111-1111-1111-1111-111111111111', 'X1', '2026-10-01', 'A', 1, 1),
  ('22222222-2222-2222-2222-222222222222', 'X1', '2026-10-01', 'A', 1, 1);
grant select, insert on public.pedidos_historico, public.dados_empresa to authenticated;
set local role authenticated;
do $$
declare n int;
begin
  -- dono A pelo sub
  perform set_config('request.jwt.claims', '{"sub":"11111111-1111-1111-1111-111111111111","role":"authenticated"}', true);
  select count(*) into n from public.pedidos_historico;
  if n <> 1 then raise exception 'RLS: A deveria ver 1 pedido, viu %', n; end if;
  select count(*) into n from public.pedidos_historico where tenant_id = '22222222-2222-2222-2222-222222222222';
  if n <> 0 then raise exception 'RLS: A viu pedido de B'; end if;
  -- user_metadata tentando se passar por B: ignorado
  perform set_config('request.jwt.claims',
    '{"sub":"11111111-1111-1111-1111-111111111111","user_metadata":{"tenant_id":"22222222-2222-2222-2222-222222222222"}}', true);
  select count(*) into n from public.dados_empresa where tenant_id = '22222222-2222-2222-2222-222222222222';
  if n <> 0 then raise exception 'RLS: user_metadata abriu dado de outra empresa'; end if;
  -- app_metadata (escrito só pelo servidor) define o tenant
  perform set_config('request.jwt.claims',
    '{"sub":"33333333-3333-3333-3333-333333333333","app_metadata":{"tenant_id":"22222222-2222-2222-2222-222222222222"}}', true);
  select count(*) into n from public.dados_empresa;
  if n <> 1 then raise exception 'RLS: app_metadata deveria dar 1 linha de B, deu %', n; end if;
  -- sem tenant no JWT: nada
  perform set_config('request.jwt.claims', '{}', true);
  select count(*) into n from public.pedidos_historico;
  if n <> 0 then raise exception 'RLS: JWT sem tenant viu % linhas', n; end if;
  -- gravar em nome de outra empresa: recusado
  perform set_config('request.jwt.claims', '{"sub":"11111111-1111-1111-1111-111111111111"}', true);
  begin
    insert into public.dados_empresa (tenant_id, chave, valor) values ('22222222-2222-2222-2222-222222222222', 'z', '{}');
    raise exception 'RLS: gravou em outra empresa';
  exception when insufficient_privilege then null;
  end;
end $$;
rollback;
SQL
echo "RLS por empresa (segunda barreira): ok"

# Item 3: ia_uso é só inserção (nem o dono da tabela altera ou apaga).
psql "$URL" -q -v ON_ERROR_STOP=1 <<'SQL'
begin;
insert into public.ia_uso (tenant_id, plano, modelo, chamadas, tokens_entrada, tokens_saida, custo_usd, reserva_usd)
  values ('11111111-1111-1111-1111-111111111111', 'cabo', 'claude-sonnet-5', 1, 100, 20, 0.0004, 0.08);
do $$ begin
  begin
    update public.ia_uso set custo_usd = 0;
    raise exception 'ia_uso: UPDATE passou';
  exception when insufficient_privilege then null;
  end;
  begin
    delete from public.ia_uso;
    raise exception 'ia_uso: DELETE passou';
  exception when insufficient_privilege then null;
  end;
  if (select count(*) from public.ia_uso) <> 1 then raise exception 'ia_uso: linha sumiu'; end if;
end $$;
rollback;
SQL
echo "ia_uso só inserção: ok"

# Item 8: audit_log é só inserção; o anon não lê.
psql "$URL" -q -v ON_ERROR_STOP=1 <<'SQL'
begin;
insert into public.audit_log (tenant_id, ator, acao, alvo, detalhes) values ('t1', 't1', 'exportacao', null, '{"formato":"csv"}');
do $$ begin
  begin
    update public.audit_log set acao = 'x';
    raise exception 'audit_log: UPDATE passou';
  exception when insufficient_privilege then null;
  end;
  begin
    delete from public.audit_log;
    raise exception 'audit_log: DELETE passou';
  exception when insufficient_privilege then null;
  end;
end $$;
set local role anon;
do $$ begin
  perform 1 from public.audit_log;
  raise exception 'audit_log: anon leu';
exception when insufficient_privilege then null;
end $$;
rollback;
SQL
echo "audit_log só inserção e fechado ao anon: ok"

# Item 9: resumo_alertas soma o custo do mês, conta assinaturas ativas e mede a fila.
psql "$URL" -q -v ON_ERROR_STOP=1 <<'SQL'
begin;
insert into public.ia_uso (tenant_id, plano, custo_usd) values ('t1', 'cabo', 1.5), ('t2', 'cabo', 2.5);
insert into public.assinaturas (tenant_id, status, plano) values ('a1', 'active', 'cabo'), ('a2', 'active', 'pro'), ('a3', 'canceled', 'pro');
insert into public.analise_jobs (id, tenant_id, status, criado_em) values (gen_random_uuid(), 'x', 'pendente', now() - interval '10 minutes');
do $$ declare r jsonb := public.resumo_alertas(); begin
  if (r->>'custo_ia_mes_usd')::numeric < 4 then raise exception 'resumo_alertas: custo %', r; end if;
  if (r->'assinaturas_ativas'->>'cabo')::int < 1 or (r->'assinaturas_ativas'->>'pro')::int <> 1 then raise exception 'resumo_alertas: assinaturas %', r; end if;
  if (r->>'fila_mais_antiga_seg')::int < 590 then raise exception 'resumo_alertas: fila %', r; end if;
end $$;
rollback;
SQL
echo "resumo_alertas: ok"

# Item 4: evento do Stripe repetido não entra duas vezes; tabela só inserção.
psql "$URL" -q -v ON_ERROR_STOP=1 <<'SQL'
begin;
insert into public.eventos_stripe (id, tipo) values ('evt_1', 'customer.subscription.updated');
do $$ begin
  begin
    insert into public.eventos_stripe (id, tipo) values ('evt_1', 'customer.subscription.updated');
    raise exception 'eventos_stripe: evento repetido entrou';
  exception when unique_violation then null;
  end;
  begin
    delete from public.eventos_stripe;
    raise exception 'eventos_stripe: DELETE passou';
  exception when insufficient_privilege then null;
  end;
end $$;
update public.assinaturas set plano = 'cabo', inadimplente_desde = now() where false;
rollback;
SQL
echo "eventos_stripe idempotente e só inserção: ok"

# Item 6: a fila nunca entrega o mesmo job a dois trabalhadores.
psql "$URL" -q -v ON_ERROR_STOP=1 <<'SQL'
begin;
insert into public.analise_jobs (id, tenant_id, status, criado_em) values
  ('00000000-0000-0000-0000-000000000001', 'a', 'pendente', now() - interval '2 minutes'),
  ('00000000-0000-0000-0000-000000000002', 'b', 'pendente', now() - interval '1 minute'),
  ('00000000-0000-0000-0000-000000000003', 'c', 'aguardando_upload', now());
do $$
declare p1 uuid; p2 uuid; p3 uuid;
begin
  select id into p1 from public.pegar_job_analise();
  select id into p2 from public.pegar_job_analise();
  select id into p3 from public.pegar_job_analise();
  if p1 <> '00000000-0000-0000-0000-000000000001' or p2 <> '00000000-0000-0000-0000-000000000002' or p3 is not null then
    raise exception 'fila: ordem ou duplicidade errada (%, %, %)', p1, p2, p3;
  end if;
  update public.analise_jobs set iniciado_em = now() - interval '7 minutes', tentativas = 3 where id = p1;
  perform public.pegar_job_analise();
  if (select status from public.analise_jobs where id = p1) <> 'erro' then raise exception 'fila: job preso não virou erro'; end if;
end $$;
rollback;
SQL
echo "fila de análises (skip locked, job preso): ok"
psql "$URL" -At -c "select table_name || ' (RLS ' || case when c.relrowsecurity then 'ligado' else 'DESLIGADO' end || ')'
  from information_schema.tables t join pg_class c on c.relname = t.table_name
  where t.table_schema='public' order by 1"
