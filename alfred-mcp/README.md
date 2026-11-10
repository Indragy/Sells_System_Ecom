> **Fora do produto (ADR 0001, adendo de 10/11/2026).** Ferramenta pessoal e
> experimental: os cálculos daqui NÃO são os do Alfred vendido (núcleo em
> `src/`), o acesso é por um único token (que no claude.ai vai na URL — trate
> o link como senha) e não há separação por empresa. Não use com dados de
> clientes.

# Alfred MCP — Agente de Compras

Servidor MCP que conecta o **Alfred** ao Claude (Desktop, claude.ai, Cowork, Claude Code).
Lê vendas (Mercado Livre + Shopee, estoque compartilhado), estoque e fornecedores, e entrega
ao Claude os números **já calculados** — o Claude só interpreta e escreve a lista de compras.

## O que ele expõe

| Tool | Para quê |
|---|---|
| `sugerir_reposicao` | **Principal.** Lista de compras com prioridade, quantidade (já no lote do fornecedor), fornecedor, valor, data de ruptura e total por fornecedor |
| `consultar_estoque` | Estoque, giro, cobertura em dias, vendas por canal, tendência |
| `vendas_por_periodo` | Vendas agregadas por SKU / canal / categoria / dia |
| `curva_abc` | Classificação A/B/C por faturamento |
| `produtos_parados` | Capital parado (sem giro ou com excesso) |
| `listar_fornecedores` | Preço, lead time, pedido mínimo, múltiplo, contato |
| `status_dados` | Origem dos dados, data de referência, recarregar cache |

**Prompt:** `analise-de-compras`, que gera o relatório semanal completo em markdown.

Todas as tools são **somente leitura**. O Alfred sugere e não compra nada.

### Regras de cálculo (`src/analises.ts`)
- **Venda média/dia** = unidades vendidas (ML + Shopee) na janela ÷ dias
- **Ponto de pedido** = venda/dia × (lead time + dias de segurança)
- **Estoque na chegada** = máx(0, estoque atual + em trânsito − venda/dia × lead time)
- **Quantidade** = venda/dia × (segurança + cobertura) − estoque na chegada, arredondada para o pedido mínimo e o múltiplo
- **Prioridade:** CRÍTICA = acaba antes da compra chegar · ALTA = abaixo do ponto de pedido · MÉDIA = chega ao ponto de pedido em até 7 dias
- **Fornecedor (auto):** o mais barato, se chegar a tempo; se não, o mais rápido

---

## 1. Instalar (Windows / PowerShell)

```powershell
cd C:\caminho\alfred-mcp
npm install
npm run build
npm run testar      # teste ponta a ponta com um cliente MCP real
```

## 2. Usar local no Claude Desktop

Abra **Claude Desktop → Configurações → Desenvolvedor → Editar config** e adicione:

```json
{
  "mcpServers": {
    "alfred": {
      "command": "node",
      "args": ["C:\\caminho\\alfred-mcp\\dist\\stdio.js"]
    }
  }
}
```

Reinicie o Claude Desktop. Teste: *"Alfred, o que preciso comprar esta semana?"*, ou use o prompt **analise-de-compras** no menu "+".

## 3. Publicar na Vercel (uso remoto: claude.ai, celular, Cowork)

1. Suba a pasta para um repositório no GitHub e importe na Vercel (ou rode `npx vercel` na pasta).
2. Em **Settings → Environment Variables**, crie `ALFRED_TOKEN` com um valor longo e aleatório.
   Para gerar no PowerShell: `[guid]::NewGuid().ToString() + [guid]::NewGuid().ToString()`
3. Faça o deploy. O endpoint fica em `https://SEU-PROJETO.vercel.app/mcp`.
4. Teste de fora: `npm run testar -- https://SEU-PROJETO.vercel.app/mcp SEU_TOKEN`

### Conectar no claude.ai
Em **Configurações → Conectores → Adicionar conector personalizado**, cole:

```
https://SEU-PROJETO.vercel.app/mcp?key=SEU_TOKEN
```

> ⚠️ O token na URL serve para o MVP com dados fictícios ou de uso pessoal. Antes de colocar
> dados reais da empresa ou vender para clientes, troque por **OAuth** (próximos passos).

## 4. Trocar os dados

Os CSVs ficam em `data/` (os atuais são fictícios, gerados por `scripts/gerar_dados.py`):

- **vendas.csv:** `data, pedido_id, canal, sku, quantidade, preco_unitario`
  (canal: `mercado_livre` ou `shopee`; data em AAAA-MM-DD ou DD/MM/AAAA)
- **estoque.csv:** `sku, nome, categoria, estoque_atual, estoque_em_transito, custo_medio, preco_venda`
- **fornecedores.csv:** `fornecedor, contato, sku, preco_unitario, lead_time_dias, pedido_minimo, multiplo`

O leitor aceita separador `,` ou `;` e números no formato `12,90`, `1.234,56` ou `R$ 12,90`.

**Google Sheets, sem redeploy:** em cada aba, use *Arquivo → Compartilhar → Publicar na web → CSV* e coloque os links em
`VENDAS_CSV_URL`, `ESTOQUE_CSV_URL` e `FORNECEDORES_CSV_URL` (Vercel ou `.env`). O cache é de 5 minutos.
Para forçar a atualização, peça ao Claude para rodar `status_dados` com `recarregar=true`.

A **data de referência** ("hoje") é a data da venda mais recente, ou `DATA_REFERENCIA`, se estiver definida.

## 5. Estrutura

```
src/dados.ts      ← camada de dados (trocar aqui por Upseller / API ML / Shopee / Supabase)
src/analises.ts   ← cálculos determinísticos
src/server.ts     ← tools + prompt MCP
src/stdio.ts      ← entrada local (Claude Desktop)
src/http.ts       ← Streamable HTTP + autenticação
api/mcp.js        ← função da Vercel
scripts/testar.ts ← teste com cliente MCP real
```

## Próximos passos sugeridos
1. **Dados reais:** criar `carregarDadosUpseller()` em `src/dados.ts` retornando o mesmo `BaseDados`.
2. **OAuth:** login por empresa, cada uma vendo só os próprios dados (necessário para vender como SaaS).
3. **Tool de escrita com aprovação:** `gerar_rascunho_pedido`, que salva o pedido como rascunho (Supabase) para o comprador aprovar.
4. **RAG:** tool `buscar_condicoes_fornecedor` sobre contratos e tabelas de preço em PDF.
