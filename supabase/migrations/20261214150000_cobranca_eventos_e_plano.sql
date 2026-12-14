-- Item 4 (G3): cobrança.
--
-- 1. eventos_stripe: cada evento do Stripe aplicado, pela chave do evento.
--    Evento reenviado (mesmo id) não é aplicado de novo. Só inserção.
-- 2. assinaturas.plano: o plano da conta, gravado SÓ pelo webhook (a partir
--    do price do Stripe). O app lê o plano daqui, nunca do navegador.
-- 3. assinaturas.inadimplente_desde: início da inadimplência, para a
--    carência de 5 dias (depois dela a conta vira Recruta, sem apagar nada).
--
-- Idempotente. Não apaga dado.
create table if not exists public.eventos_stripe (
  id text primary key,
  tipo text not null,
  criado_em_stripe bigint,
  tenant_id text,
  aplicado_em timestamptz not null default now()
);

create or replace function public.eventos_stripe_somente_insercao() returns trigger
language plpgsql as $$
begin
  raise exception 'eventos_stripe é só inserção (% recusado)', tg_op using errcode = 'insufficient_privilege';
end $$;

drop trigger if exists eventos_stripe_somente_insercao on public.eventos_stripe;
create trigger eventos_stripe_somente_insercao
  before update or delete on public.eventos_stripe
  for each row execute function public.eventos_stripe_somente_insercao();

alter table public.eventos_stripe enable row level security;
revoke all on public.eventos_stripe from anon, authenticated;

alter table public.assinaturas add column if not exists plano text;
alter table public.assinaturas add column if not exists inadimplente_desde timestamptz;
