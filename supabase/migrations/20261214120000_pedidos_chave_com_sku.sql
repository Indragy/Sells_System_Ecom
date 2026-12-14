-- Item 0 (plano Alfred pronto): um pedido com vários itens tem uma linha por SKU.
-- A chave antiga (tenant_id, id_pedido) fazia o upsert de um pedido com 3 SKUs
-- falhar ou guardar só 1 linha. Nova chave: (tenant_id, id_pedido, sku).
-- Não apaga dado: só troca a restrição. Idempotente (roda 2 vezes sem erro).
do $$
begin
  if exists (
    select 1 from pg_constraint
    where conrelid = 'public.pedidos_historico'::regclass
      and conname = 'pedidos_historico_tenant_pedido_key'
  ) then
    alter table public.pedidos_historico drop constraint pedidos_historico_tenant_pedido_key;
  end if;
  if not exists (
    select 1 from pg_constraint
    where conrelid = 'public.pedidos_historico'::regclass
      and conname = 'pedidos_historico_tenant_pedido_sku_key'
  ) then
    alter table public.pedidos_historico
      add constraint pedidos_historico_tenant_pedido_sku_key primary key (tenant_id, id_pedido, sku);
  end if;
end $$;
