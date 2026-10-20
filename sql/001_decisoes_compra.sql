-- Fase 2 do Alfred — registro das decisões do comprador.
--
-- Cada sugestão do Alfred (por SKU, por análise) é guardada junto com o que
-- o comprador decidiu de fato e, depois do período, com o resultado real
-- (vendeu / rompeu / sobrou). Base para avaliação, RAG e, no futuro,
-- fine-tuning — NADA aqui é usado para treinar modelo nesta fase.
--
-- Privacidade: os dados pertencem ao cliente (tenant_id). Não há nenhuma
-- coluna de dado pessoal de cliente final (nome, CPF, endereço etc.);
-- `decidido_por` é um identificador pseudônimo (hash), nunca nome/e-mail.
--
-- Aplicar no SQL Editor do Supabase (ou `supabase db push`). Idempotente.

create table if not exists public.decisoes_compra (
    id                      uuid primary key default gen_random_uuid(),
    tenant_id               text        not null default 'padrao',
    criado_em               timestamptz not null default now(),
    atualizado_em           timestamptz not null default now(),
    analise_id              text        not null,
    data_referencia         date        not null,            -- "hoje" da análise
    versao_alfred           text        not null,            -- commit do código
    versao_metodo_previsao  text,                            -- ex.: previsao-v1 (null = média móvel)

    sku                     text        not null,
    categoria               text,
    canal                   text,
    deposito                text,

    -- Snapshot do que o Alfred viu e sugeriu (estoque, previsão, cobertura,
    -- lead time, fornecedor e quantidade sugeridos, urgência, fatores).
    contexto                jsonb       not null,
    quantidade_sugerida     integer     not null,
    fornecedor_sugerido     text,
    urgencia                text,

    decisao                 text        not null check (decisao in ('aceitou', 'ajustou', 'recusou', 'adiou')),
    quantidade_final        integer     not null check (quantidade_final >= 0),
    fornecedor_final        text,
    motivos                 text[]      not null default '{}',
    comentario              text,
    decidido_por            text        not null,            -- pseudônimo (hash), nunca dado pessoal

    constraint decisoes_compra_motivos_validos check (
        motivos <@ array['preco', 'prazo', 'fornecedor', 'orcamento', 'promocao_planejada',
                         'demanda_diferente_da_prevista', 'outro']::text[]
    ),
    constraint decisoes_compra_unica_por_analise unique (tenant_id, analise_id, sku)
);

create index if not exists decisoes_compra_tenant_data on public.decisoes_compra (tenant_id, data_referencia desc);
create index if not exists decisoes_compra_tenant_sku on public.decisoes_compra (tenant_id, sku);

-- Fechamento do ciclo: o que aconteceu de fato no período depois da decisão.
create table if not exists public.resultados_decisao (
    decisao_id              uuid primary key references public.decisoes_compra (id) on delete cascade,
    tenant_id               text        not null default 'padrao',
    registrado_em           timestamptz not null default now(),
    periodo_inicio          date        not null,
    periodo_fim             date        not null,
    dias                    integer     not null check (dias > 0),
    vendido                 numeric     not null,
    dias_ruptura            integer     not null default 0,
    estoque_final           numeric,
    previsto_no_periodo     numeric,
    erro_previsao_relativo  numeric,                          -- (previsto − vendido) ÷ vendido
    resultado               text        not null check (resultado in ('vendeu', 'rompeu', 'sobrou', 'sem_dado'))
);

create index if not exists resultados_decisao_tenant on public.resultados_decisao (tenant_id, periodo_fim desc);

-- Só o backend (service role) lê e escreve; nada exposto à chave anônima.
alter table public.decisoes_compra enable row level security;
alter table public.resultados_decisao enable row level security;
