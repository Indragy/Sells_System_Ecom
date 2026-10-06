# CLAUDE.md — Alfred SaaS

Memória viva do projeto. Qualquer sessão futura (deste ou de outro
Claude Code) deve conseguir retomar o trabalho lendo só este arquivo.

## O que é o Alfred

"Copiloto de compras para sellers multicanal" (Mercado Livre + Shopee,
estoque compartilhado). Analisa vendas, estoque e fornecedores, e
**sugere** uma lista de compras priorizada, com justificativa. **Nunca
compra sozinho** — a decisão final é sempre do comprador.

Cliente zero: VYROX STORE (tenant `vyrox`). Depois, vendido para outros
sellers como SaaS multi-tenant.

## Regras inegociáveis (vêm do prompt original, nunca mudam sem o Sr Silva'z aprovar)

1. **Número vs. IA**: todo número (previsão, cobertura, ponto de pedido,
   quantidade sugerida, valores) vem de código Python determinístico e
   testado, em `alfred/engine/`. A IA (`alfred/ai/`) **nunca calcula** —
   só prioriza, alerta risco, explica o porquê e redige. Quando precisa
   de um número novo, chama uma tool que executa o motor. Todo número
   que aparecer no texto da IA precisa existir no `PurchasePlan` —
   validação pós-geração obrigatória.
2. **Multi-tenant de verdade**: toda tabela de negócio tem `tenant_id`.
   Todo acesso a dados passa pela camada de repositório em
   `alfred/tenancy/`, que filtra sempre por tenant. Nada de "vyrox" fixo
   em código — é só o tenant padrão de dev/seed. Existe teste
   automatizado provando isolamento entre tenants.
3. **LGPD**: descarta na ingestão qualquer dado pessoal de comprador
   (nome, CPF, endereço, telefone). Só importa data, SKU, quantidade,
   preço e canal.
4. **Nunca inventar integração**: para qualquer API externa (Upseller,
   Mercado Livre, Shopee, embeddings), consultar a documentação oficial
   antes de escrever código. Sem acesso à doc → stub + avisar o
   Sr Silva'z, nunca inventar endpoint/campo/limite.
5. **Dinheiro em `Decimal`**, nunca `float`.
6. Código e nomes técnicos em inglês; textos de interface, relatórios e
   documentos de negócio em português do Brasil.
7. Na dúvida sobre regra de negócio: perguntar, nunca supor.

## Ambiente do usuário

O Sr Silva'z roda **Windows + PowerShell** na máquina local. Esta sessão
específica (que escreveu a Fase 0) rodou num container **Linux** na
nuvem — por decisão explícita do Sr Silva'z (ver "Decisões — Fase 0"),
o trabalho segue aqui, e cada comando relevante para testar localmente
ganha também o equivalente em PowerShell.

## Stack

Python 3.12+ (`uv`), FastAPI + Typer, SQLAlchemy 2 + Alembic, SQLite
(dev) / PostgreSQL + pgvector (produção), pandas, pytest + ruff + mypy,
SDK oficial `anthropic` (modelo sempre via `ANTHROPIC_MODEL`, nunca fixo
no código), Docker Compose para o Postgres local.

## Onde isso vive dentro do repo da empresa

Este projeto (`alfred-saas/`) é um produto **separado** do Alfred que já
roda em produção para a empresa (`src/`, `api/`, `public/` na raiz do
repo, deploy no Vercel). Colocado dentro do mesmo repositório
(`Sells_System_Ecom`) por decisão explícita do Sr Silva'z — ver
"Decisões — Fase 0" — mas sem tocar em nenhum arquivo do sistema
existente. Os dois nunca compartilham `pyproject.toml`, dependências,
dados ou deploy.

## Fases (uma por vez, cada uma termina com ruff + mypy + pytest + commit + resumo + parada para aprovação)

| Fase | Entrega | Status |
|---|---|---|
| 0. Fundação | Estrutura do repo, config, docs, perguntas da seção 10 | Concluída |
| 1. Dados | Modelos canônicos, banco multi-tenant + migrations, SpreadsheetAdapter, gerador de dados fictícios, mapeamento de SKU + kits | Pendente — bloqueia o `alfred plano --tenant` de ponta a ponta |
| 2. Motor | Motor de cálculo completo + testes, CLI `alfred plano --tenant vyrox` | **Parcialmente adiantada**: fórmulas de reposição (ES/PP/qtd./EOQ), despesas fixas, cotações, pedido de compra e a calculadora "e se?" (CLI + API) já implementados, pedidos pelo Sr Silva'z antes da Fase 1 existir — ver análise da planilha. Falta ainda: demanda consolidada a partir de dados reais (depende da Fase 1), curva ABC, alertas, `PurchasePlan` e o comando `alfred plano`. |
| 3. IA | Relatório (template + IA + validação), system prompt, chat "e se?", feedback, tokens | Pendente |
| 4. RAG | Fontes por tenant, pgvector, busca híbrida, avaliação | Pendente |
| 5. Métricas | Baseline, métricas, relatório mensal de comparação | Pendente |
| 6. API + painel | Autenticação por tenant, endpoints, painel HTMX | Pendente |
| 7. Integrações | Upseller, ML, Shopee reais; Bling/Tiny stubs | Pendente |
| 8. Negócio | `docs/negocio/` (posicionamento, concorrentes, precificação, onboarding, conversa-com-o-dono) | Pendente |
| 9. Go-live interno | Rodar na VYROX com dados reais, baseline, feedback 2-3 meses | Pendente |

## Decisões — Fase 0

- **Localização**: dentro de `Sells_System_Ecom`, mas isolado em
  `alfred-saas/` (pasta própria, `pyproject.toml` próprio) — para nunca
  colidir com `src/`, `api/`, `public/`, `tests/`, `data/`, `scripts/`
  da raiz, que são do Alfred de produção da empresa e continuam
  intocados. Alternativa considerada (repo totalmente separado) foi
  explicitamente recusada pelo Sr Silva'z.
- **Ambiente**: build e testes rodam neste container Linux (decisão
  explícita do Sr Silva'z), com equivalente em PowerShell fornecido a
  cada comando relevante, já que a máquina de uso real é Windows.
- Gerenciador de pacotes: `uv` (disponível no ambiente).
- Banco em dev: SQLite por padrão em `.env.example`; Postgres+pgvector
  via `docker compose up db` para quem já quiser testar contra o banco
  de produção desde já.
- `alfred/api/main.py` e `alfred/cli.py` nesta fase só têm um
  healthcheck e um comando `versao` — plumbing para provar que o
  esqueleto instala e roda; nenhuma lógica de negócio das fases
  seguintes foi antecipada.

## Dados de referência extraídos da Planilha_Compras_Profissional.xlsx

Entre a Fase 0 e a Fase 1, o Sr Silva'z enviou uma planilha profissional
de compras (12 abas) para avaliação. Decisão: extrair só o dado de
negócio real (taxas de marketplace, parâmetros de planejamento) para
`alfred/reference_data/`, nunca a planilha em si nem as fórmulas de Excel
que já duplicam o que o motor vai calcular — ver
`alfred/reference_data/README.md` para a comparação completa de fórmulas
e as divergências encontradas.

## Decisões — estoque de segurança (Fase 2)

Resolvida a pendência levantada ao comparar com a Planilha_Compras_Profissional.xlsx:
a Fase 2 implementa o método **estatístico do prompt original**
(z × desvio-padrão da demanda diária × √lead time, com z por classe ABC —
A=95%, B=90%, C=85%) como regra, **não** o método da planilha.

Razão: o motor trabalha com venda por dia (não por trimestre), então tem
dado suficiente para desvio-padrão de verdade; e variar o nível de
serviço por classe ABC é um diferencial real do produto (protege receita
nas SKUs A, libera capital nas C) que o método uniforme da planilha não
oferece.

A fraqueza conhecida do método estatístico (instável com pouco
histórico) já é um caso de borda obrigatório do motor ("SKU novo sem
histórico", seção 5) — por isso, **fallback**: SKU com menos de 30 dias
de histórico de venda usa o método determinístico da planilha (pico de
demanda no lead time máximo − consumo esperado no lead time normal) como
buffer provisório, sempre sinalizado em `avisos` (nunca silencioso).
Revisitar o limiar de 30 dias com dado real na Fase 2.

## Pendências (perguntas em aberto)

- **Exportações reais** (seção 10 do prompt original): o Sr Silva'z tem
  exemplos reais de exportação do Upseller, do Mercado Livre e da
  Shopee? Se sim, a Fase 1 usa o formato real dessas exportações como
  base dos modelos canônicos, em vez do esquema provisório do prompt
  (vendas/estoque/fornecedores/mapeamento_sku/kits).
- **Estoque de segurança — variância do lead time**: a aba Guia (seção 5)
  lista um 4º método, "estatístico completo"
  (ES = Z × √(lead time × σ²demanda + VMD² × σ²lead time)), que também
  considera a variação do lead time do fornecedor, não só da demanda —
  relevante para fornecedor importado (lead time instável). Não
  implementado. Documentado em `alfred/rag/conhecimento/formulas_e_metodos.md`.
- **Fornecedor canônico ainda não modelado** (Fase 1): a aba
  Fornecedores tem `lead_time_maximo` (hoje só um parâmetro solto na
  calculadora, não ligado a um cadastro) e avaliação de entrega/qualidade
  (nota 0-10 = 60% pontualidade + 40% qualidade, atualizada a cada
  recebimento — ver `boas_praticas.md`). Entra quando a Fase 1
  (modelos canônicos + banco) começar.
- **Precificação / Custos Operacionais / Simulador**: a planilha resolve
  esses 3 problemas (fora do escopo atual de reposição de estoque). A
  fórmula de precificação reversa já está documentada por completo em
  `alfred/rag/conhecimento/precificacao_reversa.md` — falta só decidir
  quando essa fase entra.

## Dados, motor e RAG extraídos da planilha — resumo final

Ver `alfred/rag/ANALISE_PLANILHA.md` para a classificação completa das
12 abas. Resumo: EOQ, despesas fixas, cotação por custo pousado e
pedido de compra **já foram implementados** nesta rodada (motor +
testes + CLI + API, ver commits "feat(alfred-saas)" de 2026-10-06); a
calculadora "e se?" junta tudo isso e já está exposta tanto na CLI
(`alfred calculadora`) quanto na API (`POST /calculadora`). O único
conteúdo que virou RAG de verdade foi a aba Guia (glossário, fórmulas
explicadas, boas práticas, precificação reversa) — o resto da planilha
era dado estruturado (já extraído antes) ou lógica de motor (agora
implementada), nunca prosa para um modelo "lembrar".
