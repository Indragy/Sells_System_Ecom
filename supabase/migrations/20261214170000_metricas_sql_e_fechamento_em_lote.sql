-- Item 7: banco.
--
-- 1. metricas_periodo(tenant, inicio, fim): as mesmas contas de
--    src/historico.py:calcular_metricas_periodo, feitas no Postgres. Antes, a
--    consulta "faturamento do mês passado" baixava TODO o histórico da empresa
--    (páginas de 1.000 linhas) para somar em Python.
-- 2. fechar_decisoes_em_lote(tenant, resultados): grava o resultado de todas
--    as decisões numa só ida ao banco (antes: 1 UPDATE por decisão).
-- 3. Índice parcial para achar as decisões ainda abertas.
--
-- Só a service_role chama (revoke de anon/authenticated). Idempotente.
create or replace function public.metricas_periodo(p_tenant text, p_inicio date, p_fim date)
returns jsonb language sql stable security definer set search_path = public as $$
with periodo as (
  select * from public.pedidos_historico
   where tenant_id = p_tenant and data_venda >= p_inicio and data_venda < p_fim
), validos as (
  select *, quantidade * preco_unitario as fat from periodo
   where status_normalizado in ('entregue', 'em_transito', 'sem_status')
), totais as (
  select (select count(*) from periodo) as n_total,
         count(*) as n_validos,
         coalesce(sum(fat), 0) as faturamento,
         coalesce(sum(quantidade), 0) as unidades,
         count(custo_total_estimado) as n_com_custo,
         sum(custo_total_estimado) as despesas,
         sum(fat) filter (where custo_total_estimado is not null) as fat_com_custo
    from validos
), grupos as (
  select 'canal' as dim, canal as chave, sum(fat) f, sum(quantidade) u, count(*) p from validos where canal is not null group by canal
  union all
  select 'categoria', categoria, sum(fat), sum(quantidade), count(*) from validos where categoria is not null group by categoria
  union all
  select 'sku', sku, sum(fat), sum(quantidade), count(*) from validos group by sku
)
select jsonb_build_object(
  'n_pedidos_total', t.n_total,
  'n_pedidos_validos', t.n_validos,
  'n_pedidos_cancelados_ou_devolvidos', t.n_total - t.n_validos,
  'taxa_cancelamento_percentual', case when t.n_total > 0 then (t.n_total - t.n_validos)::numeric / t.n_total * 100 end,
  'faturamento_total', t.faturamento,
  'unidades_total', t.unidades,
  'ticket_medio', case when t.n_validos > 0 then t.faturamento / t.n_validos end,
  'por_canal', coalesce((select jsonb_object_agg(chave, jsonb_build_object('faturamento', f, 'unidades', u, 'pedidos', p)) from grupos where dim = 'canal'), '{}'),
  'por_categoria', coalesce((select jsonb_object_agg(chave, jsonb_build_object('faturamento', f, 'unidades', u, 'pedidos', p)) from grupos where dim = 'categoria'), '{}'),
  'por_sku', coalesce((select jsonb_object_agg(chave, jsonb_build_object('faturamento', f, 'unidades', u, 'pedidos', p)) from grupos where dim = 'sku'), '{}'),
  'despesas_total', case when t.n_com_custo > 0 then t.despesas end,
  'lucro_bruto_total', case when t.n_com_custo > 0 then t.fat_com_custo - t.despesas end,
  'margem_bruta_percentual', case when t.n_com_custo > 0 and t.fat_com_custo > 0 then (t.fat_com_custo - t.despesas) / t.fat_com_custo * 100 end,
  'despesas_estimativa_parcial', t.n_com_custo > 0 and t.n_com_custo < t.n_validos
)
from totais t
$$;

create or replace function public.fechar_decisoes_em_lote(p_tenant text, p_resultados jsonb)
returns integer language sql security definer set search_path = public as $$
  with r as (
    select * from jsonb_to_recordset(p_resultados) as x(
      id bigint, resultado_calculado_em timestamptz, resultado_vendeu_qtd numeric,
      resultado_rompeu boolean, resultado_sobrou_qtd numeric)
  ), feito as (
    update public.decisoes_compra d
       set resultado_calculado_em = r.resultado_calculado_em,
           resultado_vendeu_qtd = r.resultado_vendeu_qtd,
           resultado_rompeu = r.resultado_rompeu,
           resultado_sobrou_qtd = r.resultado_sobrou_qtd
      from r
     where d.id = r.id and d.tenant_id = p_tenant
    returning 1
  )
  select count(*)::integer from feito
$$;

revoke execute on function public.metricas_periodo(text, date, date) from public, anon, authenticated;
revoke execute on function public.fechar_decisoes_em_lote(text, jsonb) from public, anon, authenticated;

create index if not exists decisoes_compra_abertas_idx
  on public.decisoes_compra (tenant_id, criado_em) where resultado_calculado_em is null;
