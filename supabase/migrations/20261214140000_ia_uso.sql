-- Item 3 (G4): registro de cada uso da IA, fonte da verdade do custo.
--
-- Só inserção: um gatilho recusa UPDATE e DELETE (nem a service_role altera
-- o passado). Sem dado pessoal: só o tenant_id (uuid do usuário), plano,
-- modelo, tokens e custo. Nunca a mensagem nem a resposta.
--
-- LGPD: estas linhas são registro de cobrança/custo e ficam mesmo depois que
-- a conta é excluída (o tenant_id deixa de apontar para alguém). Se a pessoa
-- pedir a exclusão também deste registro, o caminho é manual e documentado:
-- desligar o gatilho numa transação revisada por uma pessoa (seção 7).
--
-- Idempotente. Não apaga dado.
create table if not exists public.ia_uso (
  id bigint generated always as identity primary key,
  criado_em timestamptz not null default now(),
  tenant_id text not null,
  plano text not null,
  modelo text,
  chamadas integer not null default 0 check (chamadas >= 0),
  tokens_entrada integer not null default 0 check (tokens_entrada >= 0),
  tokens_saida integer not null default 0 check (tokens_saida >= 0),
  tokens_cache_leitura integer not null default 0 check (tokens_cache_leitura >= 0),
  tokens_cache_escrita integer not null default 0 check (tokens_cache_escrita >= 0),
  custo_usd numeric(12, 6),
  reserva_usd numeric(12, 6)
);

create index if not exists ia_uso_tenant_criado_em on public.ia_uso (tenant_id, criado_em);

create or replace function public.ia_uso_somente_insercao() returns trigger
language plpgsql as $$
begin
  raise exception 'ia_uso é só inserção (% recusado)', tg_op using errcode = 'insufficient_privilege';
end $$;

drop trigger if exists ia_uso_somente_insercao on public.ia_uso;
create trigger ia_uso_somente_insercao
  before update or delete on public.ia_uso
  for each row execute function public.ia_uso_somente_insercao();

revoke all on public.ia_uso from anon, authenticated;
alter table public.ia_uso enable row level security;
drop policy if exists empresa_isolada on public.ia_uso;
create policy empresa_isolada on public.ia_uso
  as permissive for select to authenticated
  using (tenant_id = coalesce((select auth.jwt() -> 'app_metadata' ->> 'tenant_id'), (select auth.uid())::text));
