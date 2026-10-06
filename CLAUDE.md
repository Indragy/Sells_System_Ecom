# CLAUDE.md — regras do projeto Alfred

Leia este arquivo inteiro antes de qualquer mudança. Ele é a memória do
projeto entre sessões. **Atualize a seção "Estado atual" ao fim de cada fase.**

## O produto

Alfred é um SaaS de IA para o setor de compras de e-commerces que vendem no
Mercado Livre e na Shopee com estoque compartilhado. Cliente zero: tenant
`vyrox`. Depois será vendido para outros sellers, então tudo é construído
como **produto comercial**, nunca como script interno.

Ele **sugere** compras priorizadas com justificativa. **Nunca compra sozinho.**

## Regras inegociáveis

1. **Número vem de código, nunca da IA.** Previsão, cobertura, ponto de
   pedido, quantidade sugerida e valores saem de funções puras e testadas em
   `alfred/engine/`. A IA só prioriza, alerta, explica e redige. Precisa de
   um número novo? Tool use que chama o motor. Tabelas de relatório são
   renderizadas por template; números no texto da IA são validados contra o
   `PurchasePlan`.
2. **Multi-tenant.** Toda tabela de negócio tem `tenant_id`. Todo acesso a
   dados passa pela camada de repositório, que **sempre** filtra por tenant.
   Nada de "VYROX" fixo no código. Deve existir teste provando isolamento.
3. **Dinheiro em `Decimal`**, nunca `float`.
4. **LGPD.** Dados pessoais de comprador (nome, CPF, endereço, telefone) são
   descartados na ingestão. Logs estruturados (`alfred/log.py`) sem PII.
5. **APIs externas** (Upseller, ML, Shopee, Bling, Tiny, embeddings): consultar
   a documentação oficial antes de codar. Nunca inventar endpoint, campo ou
   limite. Sem documentação → stub com a interface + avisar o usuário.
6. **Modelo da Anthropic** vem de `ANTHROPIC_MODEL`. Nunca fixo no código.
7. **Na dúvida sobre regra de negócio, perguntar** em vez de supor.
8. Nunca commitar segredos (`.env` está no `.gitignore`).

## Convenções

- Código e nomes técnicos em **inglês**; textos de interface, relatórios,
  mensagens de CLI e documentos em **português do Brasil**.
- Cada função do motor tem docstring explicando a fórmula.
- Python 3.12+, `uv`, FastAPI, Typer, SQLAlchemy 2 + Alembic, pandas,
  pytest, ruff, mypy (strict), SDK `anthropic`.
- SQLite em dev; PostgreSQL + pgvector em produção (`docker-compose.yml`).

## Como trabalhar com o usuário

- Chamar o usuário de **Sr Silva'z**, sempre em português do Brasil.
- Ambiente dele: **Windows + PowerShell**. Todo comando passado a ele deve
  funcionar no PowerShell (`Copy-Item`, `curl.exe`, `$env:VAR = "x"`, etc.).
- **Trabalho em fases.** Ao fim de cada fase: rodar `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy` e `uv run pytest`; commitar
  com mensagem clara; mostrar resumo (o que foi feito, como testar no
  PowerShell, decisões, pendências) e **parar esperando aprovação**.

## Convivência com o sistema legado

O sistema anterior (chat web `src/` + `api/index.py` + `public/`, servidor
MCP em `alfred-mcp/`) segue em produção no Vercel até o produto novo ter
paridade. Regras:

- Não alterar `src/`, `api/`, `public/`, `alfred-mcp/` como parte das fases
  novas, salvo pedido explícito.
- ruff/mypy cobrem só `alfred/` e `tests/alfred/`; `uv run pytest` roda os
  testes dos dois sistemas.
- O Vercel instala dependências a partir de `pyproject.toml` + `uv.lock`
  (tem precedência sobre `api/requirements.txt`). Por isso `supabase` e
  `python-multipart` estão nas dependências principais. Ao mexer nas
  dependências, conferir que o legado continua importando com
  `uv sync --no-dev`.

## Estado atual

**Fase concluída:** 0 — Fundação.

Feito na Fase 0:
- Pacote `alfred/` com subpacotes por fase, `config.py` (pydantic-settings),
  `log.py` (JSON sem PII), CLI (`alfred versao`, `alfred diagnostico`) e API
  com `/health`.
- `pyproject.toml` + `uv.lock`, `.env.example`, `Dockerfile`,
  `docker-compose.yml` (pgvector/pgvector:pg16 + API).
- README novo; README antigo e briefing de frontend movidos para `docs/legado/`.

Decisões:
- Produto novo construído ao lado do legado, sem apagá-lo.
- Esquema de planilhas da Fase 1 depende da resposta do usuário sobre
  exportações reais (seção 10 do prompt).

Pendências:
- Validar `docker compose up` numa máquina com Docker (não foi possível no
  ambiente de desenvolvimento: limite de download do Docker Hub).
- Confirmar no preview do Vercel que o deploy legado continua funcionando
  com `pyproject.toml` + `uv.lock` na raiz.
- Aguardando exemplos reais de exportação (Upseller, ML, Shopee) para a Fase 1.

**Próxima fase:** 1 — Dados.
