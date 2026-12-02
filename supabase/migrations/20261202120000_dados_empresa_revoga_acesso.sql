-- Fase II (prova de segurança): dados_empresa passa a ter o mesmo "negar
-- tudo" das outras tabelas — além do RLS sem policy, o acesso direto de
-- anon/authenticated é revogado. Só o backend (service_role) lê, filtrando
-- por tenant_id. Guarda parâmetros, fornecedores, contatos (cifrados),
-- credenciais de integração (cifradas), perfil e rascunhos. Idempotente.

begin;

alter table public.dados_empresa enable row level security;
revoke all on public.dados_empresa from anon, authenticated;

commit;
