> **ARQUIVADO (10/11/2026).** Este protótipo não é o produto. O núcleo único do
> Alfred é `src/` + `api/` na raiz do repositório — ver
> [`docs/adr/0001-nucleo-unico.md`](../docs/adr/0001-nucleo-unico.md).
> Nada aqui entra no CI, no deploy ou na instalação.

# Alfred — copiloto de compras para sellers multicanal

SaaS multi-tenant de IA para o setor de compras de e-commerces que vendem
no Mercado Livre e na Shopee com estoque compartilhado. Analisa vendas,
estoque e fornecedores, e **sugere** uma lista de compras priorizada, com
justificativa. **Nunca compra sozinho** — a decisão final é sempre do
comprador.

> Projeto separado do Alfred que já roda em produção para a empresa
> (pastas `src/`, `api/`, `public/` na raiz deste mesmo repositório).
> Veja `CLAUDE.md` para as regras completas e o estado atual do projeto.

## Princípio de arquitetura

Todo número (previsão, cobertura, ponto de pedido, quantidade sugerida,
valores) vem de código Python determinístico e testado, em
`alfred/engine/`. A IA nunca calcula — só prioriza, explica e redige, e
chama uma ferramenta quando precisa de um número novo.

## Stack

Python 3.12+ (`uv`) · FastAPI + Typer · SQLAlchemy 2 + Alembic · SQLite
(dev) / PostgreSQL + pgvector (produção) · pandas · pytest + ruff + mypy ·
SDK oficial `anthropic` · Docker Compose.

## Como rodar (dev)

Linux/macOS:

```bash
cd alfred-saas
uv sync --extra dev
cp .env.example .env            # edite com sua ANTHROPIC_API_KEY, etc.
docker compose up -d db         # opcional: só se for usar Postgres em vez de SQLite
uv run alfred versao            # smoke test da CLI
uv run uvicorn alfred.api.main:app --reload   # smoke test da API (http://localhost:8000/health)
uv run pytest
uv run ruff check .
uv run mypy alfred
```

Windows (PowerShell), equivalente:

```powershell
cd alfred-saas
uv sync --extra dev
Copy-Item .env.example .env     # edite com sua ANTHROPIC_API_KEY, etc.
docker compose up -d db         # opcional: só se for usar Postgres em vez de SQLite
uv run alfred versao
uv run uvicorn alfred.api.main:app --reload
uv run pytest
uv run ruff check .
uv run mypy alfred
```

## Estrutura

```
alfred-saas/
  alfred/
    engine/     # motor de cálculo determinístico (Fase 2)
    ai/         # relatório, system prompt, chat "e se?" (Fase 3)
    rag/        # conhecimento fora das planilhas, pgvector (Fase 4)
    metrics/    # baseline e case de sucesso (Fase 5)
    adapters/   # DataSourceAdapter: Spreadsheet, Upseller, ML, Shopee... (Fase 1)
    models/     # modelos canônicos (Pydantic) + ORM (Fase 1)
    db/         # engine/sessão SQLAlchemy (Fase 1)
    tenancy/    # camada de repositório multi-tenant (Fase 1)
    api/        # FastAPI — só /health nesta fase (Fase 6 para o resto)
    cli.py      # Typer — só `alfred versao` nesta fase
  alembic/      # migrations (Fase 1)
  docs/negocio/ # posicionamento, concorrentes, precificação... (Fase 8)
  tests/
```

## Fases

Ver a tabela de fases e o status atual em `CLAUDE.md`. Uma fase por vez,
cada uma termina com `ruff` + `mypy` + `pytest` + commit + resumo, e
espera aprovação antes de seguir.
