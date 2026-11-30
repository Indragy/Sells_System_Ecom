-- Documentos JSON por empresa: parâmetros financeiros por canal (Modos do
-- Alfred) e rascunhos de conteúdo. Mesmo isolamento das outras tabelas:
-- o backend (service_role) filtra por tenant_id; RLS ligado sem policy para
-- anon/authenticated, então o navegador nunca lê esta tabela direto.
-- Idempotente.

begin;

create table if not exists public.dados_empresa (
  tenant_id     text        not null,
  chave         text        not null,
  valor         jsonb       not null,
  atualizado_em timestamptz not null default now(),
  primary key (tenant_id, chave)
);

alter table public.dados_empresa enable row level security;

commit;
