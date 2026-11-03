-- Login de clientes (Supabase Auth) + isolamento por empresa.
--
-- Cada linha de dado de cliente passa a ter `tenant_id` = id do usuário no
-- Supabase Auth (ver src/auth.py). O backend usa a service_role e filtra
-- TODA leitura/gravação por tenant_id; o RLS abaixo garante que o navegador
-- (chaves anon/authenticated) nunca lê nenhuma tabela diretamente.
--
-- Idempotente: pode ser aplicada de novo sem efeito colateral.
-- Dados gravados antes desta migração (piloto) ficam com tenant_id
-- 'default' — para passá-los a uma conta real:
--   update public.pedidos_historico set tenant_id = '<uuid do usuário>' where tenant_id = 'default';
--   (idem para snapshots_importacao, chat_logs e decisoes_compra)

begin;

-- 1. Coluna tenant_id obrigatória em todas as tabelas com dado de cliente.
alter table public.pedidos_historico   add column if not exists tenant_id text;
alter table public.snapshots_importacao add column if not exists tenant_id text;
alter table public.chat_logs            add column if not exists tenant_id text;
alter table public.decisoes_compra      add column if not exists tenant_id text;

update public.pedidos_historico    set tenant_id = 'default' where tenant_id is null;
update public.snapshots_importacao set tenant_id = 'default' where tenant_id is null;
update public.chat_logs            set tenant_id = 'default' where tenant_id is null;
update public.decisoes_compra      set tenant_id = 'default' where tenant_id is null;

-- Sem default: o backend SEMPRE informa o tenant. Uma gravação sem tenant
-- é um bug e deve falhar, nunca cair silenciosamente num tenant genérico.
alter table public.pedidos_historico    alter column tenant_id drop default, alter column tenant_id set not null;
alter table public.snapshots_importacao alter column tenant_id drop default, alter column tenant_id set not null;
alter table public.chat_logs            alter column tenant_id drop default, alter column tenant_id set not null;
alter table public.decisoes_compra      alter column tenant_id drop default, alter column tenant_id set not null;

-- 2. Dedup de pedidos passa de (id_pedido) para (tenant_id, id_pedido):
--    o mesmo número de pedido em duas empresas são dois pedidos diferentes.
do $$
declare
  restricao record;
  indice record;
  tinha_pk boolean := false;
begin
  for restricao in
    select c.conname, c.contype
    from pg_constraint c
    where c.conrelid = 'public.pedidos_historico'::regclass
      and c.contype in ('p', 'u')
      and c.conkey = array[(select attnum from pg_attribute
                            where attrelid = 'public.pedidos_historico'::regclass
                              and attname = 'id_pedido')]::smallint[]
  loop
    if restricao.contype = 'p' then tinha_pk := true; end if;
    execute format('alter table public.pedidos_historico drop constraint %I', restricao.conname);
  end loop;

  -- Índice único "solto" (criado com create unique index) só em id_pedido.
  for indice in
    select i.indexrelid::regclass as nome
    from pg_index i
    where i.indrelid = 'public.pedidos_historico'::regclass
      and i.indisunique and not i.indisprimary
      and i.indkey::text = (select attnum::text from pg_attribute
                            where attrelid = 'public.pedidos_historico'::regclass
                              and attname = 'id_pedido')
  loop
    execute format('drop index %s', indice.nome);
  end loop;

  if not exists (
    select 1 from pg_constraint
    where conrelid = 'public.pedidos_historico'::regclass and conname = 'pedidos_historico_tenant_pedido_key'
  ) then
    if tinha_pk then
      alter table public.pedidos_historico
        add constraint pedidos_historico_tenant_pedido_key primary key (tenant_id, id_pedido);
    else
      alter table public.pedidos_historico
        add constraint pedidos_historico_tenant_pedido_key unique (tenant_id, id_pedido);
    end if;
  end if;
end $$;

-- 3. Índices das consultas quentes (toda consulta filtra por tenant_id).
create index if not exists pedidos_historico_tenant_data_idx on public.pedidos_historico (tenant_id, data_venda);
create index if not exists snapshots_importacao_tenant_idx  on public.snapshots_importacao (tenant_id);
create index if not exists chat_logs_tenant_criado_idx      on public.chat_logs (tenant_id, criado_em);
create index if not exists decisoes_compra_tenant_criado_idx on public.decisoes_compra (tenant_id, criado_em);

-- 4. RLS ligado em todas as tabelas, sem nenhuma policy para anon/authenticated:
--    só a service_role (backend) acessa. Defesa extra: sem privilégio de tabela.
alter table public.pedidos_historico    enable row level security;
alter table public.snapshots_importacao enable row level security;
alter table public.chat_logs            enable row level security;
alter table public.decisoes_compra      enable row level security;

revoke all on public.pedidos_historico, public.snapshots_importacao, public.chat_logs, public.decisoes_compra
  from anon, authenticated;

commit;
