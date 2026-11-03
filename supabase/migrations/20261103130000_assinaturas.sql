-- Assinatura paga de cada empresa (Stripe Billing), escrita só pelo webhook
-- do Stripe (src/assinatura.py) e lida pelo backend em toda rota paga.
-- Uma linha por empresa; o Stripe é a fonte da verdade (o webhook regrava o
-- estado completo a cada evento, então reprocessar é idempotente).

begin;

create table if not exists public.assinaturas (
  tenant_id                  text primary key,
  stripe_customer_id         text,
  stripe_subscription_id     text,
  status                     text not null,
  price_id                   text,
  periodo_atual_fim          timestamptz,
  cancelar_no_fim_do_periodo boolean not null default false,
  criado_em                  timestamptz not null default now(),
  atualizado_em              timestamptz not null default now()
);

create index if not exists assinaturas_stripe_customer_idx on public.assinaturas (stripe_customer_id);

alter table public.assinaturas enable row level security;
revoke all on public.assinaturas from anon, authenticated;

commit;
