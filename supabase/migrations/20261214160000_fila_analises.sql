-- Item 6: fila de análises de planilhas (upload direto ao Storage).
--
-- analise_jobs: um job por envio de planilhas. O trabalhador pega o próximo
-- com pegar_job_analise() (for update skip locked: duas instâncias nunca
-- pegam o mesmo). Job preso por mais de 6 minutos volta para a fila; na
-- terceira tentativa vira erro. O balde "planilhas" é privado; os arquivos
-- entram por link assinado e são apagados depois de processados.
--
-- Idempotente. Não apaga dado.
create table if not exists public.analise_jobs (
  id uuid primary key,
  tenant_id text not null,
  status text not null check (status in ('aguardando_upload', 'pendente', 'processando', 'concluida', 'erro')),
  arquivos jsonb not null default '[]'::jsonb,
  tentativas integer not null default 0,
  erro text,
  resultado jsonb,
  criado_em timestamptz not null default now(),
  enviado_em timestamptz,
  iniciado_em timestamptz,
  concluido_em timestamptz
);

create index if not exists analise_jobs_fila on public.analise_jobs (status, criado_em);
create index if not exists analise_jobs_tenant on public.analise_jobs (tenant_id, criado_em);

alter table public.analise_jobs enable row level security;
revoke all on public.analise_jobs from anon, authenticated;
drop policy if exists empresa_isolada on public.analise_jobs;
create policy empresa_isolada on public.analise_jobs
  as permissive for select to authenticated
  using (tenant_id = coalesce((select auth.jwt() -> 'app_metadata' ->> 'tenant_id'), (select auth.uid())::text));

create or replace function public.pegar_job_analise() returns setof public.analise_jobs
language plpgsql security definer set search_path = public as $$
begin
  update public.analise_jobs set status = 'erro', concluido_em = now(),
         erro = 'A análise demorou demais e foi interrompida. Tente de novo com menos meses de vendas.'
   where status = 'processando' and iniciado_em < now() - interval '6 minutes' and tentativas >= 3;
  return query
  update public.analise_jobs j
     set status = 'processando', iniciado_em = now(), tentativas = j.tentativas + 1
   where j.id = (
     select id from public.analise_jobs
      where status = 'pendente'
         or (status = 'processando' and iniciado_em < now() - interval '6 minutes')
      order by criado_em
      for update skip locked
      limit 1)
  returning j.*;
end $$;

revoke execute on function public.pegar_job_analise() from public, anon, authenticated;

do $$
begin
  if exists (select 1 from information_schema.tables where table_schema = 'storage' and table_name = 'buckets') then
    insert into storage.buckets (id, name, public, file_size_limit)
    values ('planilhas', 'planilhas', false, 20971520)
    on conflict (id) do nothing;
  end if;
end $$;
