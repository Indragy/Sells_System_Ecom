-- Item 8 (segurança): trilha de auditoria das ações sensíveis.
--
-- Só inserção: um gatilho recusa UPDATE e DELETE. Guarda QUEM (tenant e
-- ator), O QUÊ (ação curta), EM QUÊ (alvo: id) e números. Nunca o conteúdo:
-- mensagem, planilha, texto de memória ou documento não entram aqui
-- (src/auditoria.py filtra os detalhes antes de gravar).
--
-- Idempotente. Não apaga dado.
create table if not exists public.audit_log (
  id bigint generated always as identity primary key,
  criado_em timestamptz not null default now(),
  tenant_id text not null,
  ator text not null,
  acao text not null check (length(acao) <= 64),
  alvo text check (length(alvo) <= 128),
  detalhes jsonb not null default '{}'::jsonb
);

create index if not exists audit_log_tenant_criado_em on public.audit_log (tenant_id, criado_em);

create or replace function public.audit_log_somente_insercao() returns trigger
language plpgsql as $$
begin
  raise exception 'audit_log é só inserção (% recusado)', tg_op using errcode = 'insufficient_privilege';
end $$;

drop trigger if exists audit_log_somente_insercao on public.audit_log;
create trigger audit_log_somente_insercao
  before update or delete on public.audit_log
  for each row execute function public.audit_log_somente_insercao();

revoke all on public.audit_log from anon, authenticated;
alter table public.audit_log enable row level security;
drop policy if exists empresa_isolada on public.audit_log;
create policy empresa_isolada on public.audit_log
  as permissive for select to authenticated
  using (tenant_id = coalesce((select auth.jwt() -> 'app_metadata' ->> 'tenant_id'), (select auth.uid())::text));
