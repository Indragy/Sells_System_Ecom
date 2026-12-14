-- Item 2 (G1): RLS como SEGUNDA barreira de isolamento entre empresas.
--
-- A primeira barreira continua no backend: ele usa a service_role e filtra toda
-- leitura e gravação pelo tenant_id do usuário autenticado (src/auth.py: o id do
-- usuário no Supabase Auth, nunca um valor do corpo da requisição).
--
-- Hoje anon e authenticated não têm NENHUM privilégio nestas tabelas (revoke all
-- nas migrações anteriores), e isso não muda aqui. As políticas abaixo valem se
-- algum dia um privilégio for concedido por engano ou de propósito: cada linha só
-- fica visível para o dono. O tenant vem do JWT assinado pelo Supabase:
--   1. app_metadata.tenant_id (só o servidor escreve; para empresas com vários
--      usuários no futuro);
--   2. senão, o id do usuário (sub), que é o tenant_id usado hoje.
-- NUNCA user_metadata: o próprio usuário edita esse campo.
-- Sem tenant no JWT, a expressão dá null e nenhuma linha passa (falha fechada).
--
-- Idempotente. Não concede privilégio nenhum e não apaga dado.
do $$
declare
  tabela text;
begin
  foreach tabela in array array[
    'pedidos_historico', 'snapshots_importacao', 'chat_logs', 'decisoes_compra', 'dados_empresa', 'assinaturas'
  ] loop
    execute format('alter table public.%I enable row level security', tabela);
    execute format('drop policy if exists empresa_isolada on public.%I', tabela);
    execute format(
      $p$create policy empresa_isolada on public.%I
           as permissive for all to authenticated
           using (tenant_id = coalesce((select auth.jwt() -> 'app_metadata' ->> 'tenant_id'), (select auth.uid())::text))
           with check (tenant_id = coalesce((select auth.jwt() -> 'app_metadata' ->> 'tenant_id'), (select auth.uid())::text))$p$,
      tabela
    );
  end loop;
end $$;
