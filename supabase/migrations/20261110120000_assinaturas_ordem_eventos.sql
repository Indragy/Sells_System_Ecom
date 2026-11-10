-- Ordem dos eventos do Stripe (auditoria independente de 10/11/2026): guarda
-- a data (epoch) do último evento aplicado; evento mais antigo é ignorado.
begin;
alter table public.assinaturas add column if not exists ultimo_evento_em bigint;
commit;
