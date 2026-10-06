# Alfred — copiloto de compras para sellers multicanal

O **Alfred** analisa vendas do Mercado Livre e da Shopee, o estoque
compartilhado e os dados dos fornecedores, e **sugere** uma lista de compras
priorizada, com justificativa. **Ele nunca compra sozinho**: a decisão final
é sempre do comprador.

**Promessa:** menos ruptura e menos capital parado em estoque.

**Princípio de arquitetura:** todo número vem de código Python determinístico
e testado (`alfred/engine/`). A IA (Anthropic) só prioriza, alerta, explica e
redige. Quando precisa de um número novo, chama uma ferramenta que executa o
motor.

> **Status:** Fase 0 (fundação) concluída. O sistema anterior (chat web em
> `src/`, `api/`, `public/` e o servidor MCP em `alfred-mcp/`) continua no ar
> e documentado em [`docs/legado/README-v0.md`](docs/legado/README-v0.md)
> até o produto novo atingir paridade.

## Estrutura

```
alfred/               produto novo (SaaS multi-tenant)
  config.py           configuração via .env
  log.py              logs estruturados em JSON, sem dados pessoais
  cli.py              CLI `alfred ...`
  api/                API REST (FastAPI)                       — Fase 6
  domain/             modelos canônicos (Pydantic)              — Fase 1
  db/                 banco multi-tenant + repositórios         — Fase 1
  adapters/           planilha, Upseller, ML, Shopee, Bling...  — Fases 1 e 7
  engine/             motor de cálculo determinístico           — Fase 2
  ai/                 relatório, chat "e se?", feedback          — Fase 3
    prompts/          system prompts versionados
  rag/                conhecimento por tenant (pgvector)         — Fase 4
  metrics/            baseline e métricas do case                — Fase 5
tests/alfred/         testes do produto novo
docs/legado/          documentação do sistema anterior
src/ api/ public/     sistema anterior (deploy atual no Vercel)
alfred-mcp/           servidor MCP do sistema anterior
```

## Como rodar (Windows + PowerShell)

Requer **Python 3.12+** e **[uv](https://docs.astral.sh/uv/)**. Para instalar
o uv no PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Na pasta do projeto:

```powershell
Copy-Item .env.example .env    # depois edite o .env
uv sync                        # cria o .venv e instala tudo
uv run alfred versao
uv run alfred diagnostico      # mostra a configuração ativa, sem segredos
```

### Qualidade (rode antes de cada commit)

```powershell
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
```

`uv run pytest` roda os testes do produto novo **e** do sistema anterior.

### API local

```powershell
uv run uvicorn alfred.api.app:app --reload
# abra http://localhost:8000/docs
```

### Docker Compose (PostgreSQL + pgvector + API)

Requer o Docker Desktop.

```powershell
docker compose up -d --build
curl.exe http://localhost:8000/health
docker compose down            # para tudo (os dados do banco ficam no volume)
```

## Configuração

Tudo vem do `.env` (veja `.env.example`). O nome do modelo da Anthropic vem
de `ANTHROPIC_MODEL`, nunca fixo no código. Sem `ANTHROPIC_API_KEY` e
`ANTHROPIC_MODEL`, a camada de IA fica desligada. Nunca faça commit do `.env`.

## Roteiro

| Fase | Entrega | Status |
|---|---|---|
| 0 | Fundação | ✅ |
| 1 | Dados: modelos canônicos, banco multi-tenant, planilhas, mapeamento de SKU e kits | ⏳ |
| 2 | Motor de cálculo + `alfred plano` | ⏳ |
| 3 | IA: relatório, chat "e se?", feedback, tokens | ⏳ |
| 4 | RAG com avaliação | ⏳ |
| 5 | Métricas e baseline | ⏳ |
| 6 | API + painel HTMX | ⏳ |
| 7 | Integrações (Upseller, ML, Shopee, Bling, Tiny) | ⏳ |
| 8 | Documentos de negócio | ⏳ |
| 9 | Go-live interno | ⏳ |
