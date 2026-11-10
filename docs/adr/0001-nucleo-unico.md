# ADR 0001 — Um único núcleo: `src/` (Alfred) — `alfred-saas/` fica arquivado

- **Data:** 10/11/2026
- **Status:** aceita

## Contexto

O repositório tinha dois "Alfreds":

| | `src/` + `api/` (Alfred) | `alfred-saas/` |
|---|---|---|
| Tamanho | ~9.500 linhas de Python | ~1.200 linhas |
| Testes | 540+ (com a bateria T01–T21 da auditoria) | poucos, sem a bateria |
| Uso real | é o que o dono usa e o que está publicado | nunca usado com dados reais |
| Multiempresa | Supabase Auth + `tenant_id` + RLS | modelo próprio (SQLAlchemy/Alembic), não ligado |
| Integrações | planilhas; `FonteDeDados` pronta para APIs | pasta `adapters/` vazia |

Manter os dois dividia correções (a auditoria de 05/11 já mostrava regras
diferentes entre eles) e confunde quem compra ou mantém o produto.

## Decisão

1. **O núcleo do produto é `src/` + `api/`.** Toda correção, integração e o RAG
   entram só nele.
2. **`alfred-saas/` fica arquivado** como protótipo: não entra no CI, no deploy
   nem na documentação de instalação. Não é apagado agora para não perder o
   histórico de ideias.
3. Boas ideias do protótipo que valem trazer para o núcleo, quando houver
   necessidade concreta: dinheiro em `Decimal` nos totais financeiros e
   descarte explícito de dados pessoais do comprador na importação (LGPD).

## Consequências

- `pytest.ini` e `ruff.toml` já excluem `alfred-saas/`; o CI só testa o núcleo.
- A interface de origem de dados é `src/fontes.FonteDeDados` (não a
  `DataSourceAdapter` planejada no protótipo).
- Apagar `alfred-saas/` de vez fica para quando o dono confirmar que não quer
  nada dele (decisão do dono, não técnica).
