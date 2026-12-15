-- Item 9 (F): números que os alertas olham, numa só consulta.
--   custo_ia_mes_usd       soma de ia_uso.custo_usd desde o 1º dia do mês (UTC)
--   assinaturas_ativas     {plano: quantidade} com status 'active'
--   fila_mais_antiga_seg   idade do job pendente mais antigo (null se vazia)
--   fila_pendentes         quantos jobs pendentes
-- Só a service_role chama. Idempotente.
create or replace function public.resumo_alertas()
returns jsonb language sql stable security definer set search_path = public as $$
  select jsonb_build_object(
    'custo_ia_mes_usd', coalesce((select sum(custo_usd) from public.ia_uso
                                   where criado_em >= date_trunc('month', now() at time zone 'utc') at time zone 'utc'), 0),
    'assinaturas_ativas', coalesce((select jsonb_object_agg(plano, n) from (
                                      select coalesce(plano, 'recruta') as plano, count(*) as n
                                        from public.assinaturas where status = 'active' group by 1) a), '{}'::jsonb),
    'fila_mais_antiga_seg', (select extract(epoch from now() - min(criado_em))::bigint
                               from public.analise_jobs where status = 'pendente'),
    'fila_pendentes', (select count(*) from public.analise_jobs where status = 'pendente')
  )
$$;

revoke execute on function public.resumo_alertas() from public, anon, authenticated;
