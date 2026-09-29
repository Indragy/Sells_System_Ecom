/**
 * Definição do servidor MCP do Alfred: tools (somente leitura) + prompt de análise.
 * Usado tanto pelo transporte stdio (Claude Desktop) quanto pelo HTTP (Vercel).
 */
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";
import { carregarDados } from "./dados.js";
import {
  consultarEstoque,
  curvaAbc,
  listarFornecedores,
  produtosParados,
  sugerirReposicao,
  vendasPorPeriodo,
} from "./analises.js";

export const VERSAO = "0.1.0";

const somenteLeitura = { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false } as const;

function resposta(dados: unknown) {
  return { content: [{ type: "text" as const, text: JSON.stringify(dados, null, 2) }] };
}

function erro(e: unknown) {
  const msg = e instanceof Error ? e.message : String(e);
  return { isError: true, content: [{ type: "text" as const, text: `Erro no Alfred: ${msg}` }] };
}

const diasSchema = (padrao: number, desc: string) => z.number().int().min(1).max(365).default(padrao).describe(desc);
const canalSchema = z.enum(["mercado_livre", "shopee"]).optional().describe("Filtrar por canal. Omitir = todos os canais.");

export function criarServidor(): McpServer {
  const server = new McpServer(
    { name: "alfred-compras", title: "Alfred — Agente de Compras", version: VERSAO },
    {
      instructions:
        "Alfred é o agente de compras de um e-commerce que vende no Mercado Livre e na Shopee com ESTOQUE COMPARTILHADO. " +
        "Todas as contas (giro, cobertura, ponto de pedido, quantidades, valores) já vêm calculadas pelas tools — não recalcule nem invente números. " +
        "Para montar uma lista de compras, use `sugerir_reposicao`; use as outras tools para contexto. " +
        "O Alfred só sugere: nunca afirme que um pedido foi feito. Responda em português do Brasil.",
    },
  );

  server.registerTool(
    "sugerir_reposicao",
    {
      title: "Sugerir reposição de estoque",
      description:
        "Calcula a lista de compras sugerida: para cada SKU com venda, compara estoque (atual + em trânsito) com o ponto de pedido " +
        "e devolve prioridade (CRITICA/ALTA/MEDIA), quantidade sugerida já arredondada para pedido mínimo/múltiplo, fornecedor escolhido, " +
        "valor estimado, data prevista de ruptura e totais por fornecedor. É a tool principal do Alfred.",
      inputSchema: {
        dias_analise: diasSchema(30, "Janela de vendas usada para calcular o giro (dias)."),
        cobertura_dias: z.number().int().min(1).max(180).default(30).describe("Quantos dias de venda a compra deve cobrir após a chegada."),
        estoque_seguranca_dias: z.number().int().min(0).max(60).default(7).describe("Dias de estoque de segurança."),
        estrategia_fornecedor: z
          .enum(["auto", "mais_barato", "mais_rapido"])
          .default("auto")
          .describe("auto = mais barato se chegar a tempo, senão o mais rápido."),
        incluir_atencao: z.boolean().default(true).describe("Incluir itens MEDIA (atingem o ponto de pedido em até 7 dias)."),
        sku: z.string().optional().describe("Analisar só um SKU."),
      },
      annotations: { title: "Sugerir reposição", ...somenteLeitura },
    },
    async (args) => {
      try { return resposta(sugerirReposicao(await carregarDados(), args)); } catch (e) { return erro(e); }
    },
  );

  server.registerTool(
    "consultar_estoque",
    {
      title: "Consultar estoque",
      description:
        "Lista SKUs com estoque atual, em trânsito, valor em estoque, venda média/dia, vendas por canal, tendência e dias de cobertura. " +
        "Ordenado do menor para o maior tempo de cobertura. Aceita busca por SKU, nome ou categoria.",
      inputSchema: {
        busca: z.string().optional().describe("Trecho do SKU, nome ou categoria."),
        dias_analise: diasSchema(30, "Janela de vendas para calcular giro e cobertura."),
        cobertura_maxima_dias: z.number().min(0).optional().describe("Mostrar só itens com cobertura (com trânsito) até N dias."),
      },
      annotations: { title: "Consultar estoque", ...somenteLeitura },
    },
    async (args) => {
      try { return resposta(consultarEstoque(await carregarDados(), args)); } catch (e) { return erro(e); }
    },
  );

  server.registerTool(
    "vendas_por_periodo",
    {
      title: "Vendas por período",
      description:
        "Resumo de vendas agregado (unidades, pedidos, faturamento, média/dia) por SKU, canal, categoria ou dia, com filtros opcionais.",
      inputSchema: {
        dias: diasSchema(30, "Últimos N dias."),
        agrupar_por: z.enum(["sku", "canal", "categoria", "dia"]).default("sku"),
        canal: canalSchema,
        sku: z.string().optional().describe("Filtrar por um SKU."),
        limite: z.number().int().min(1).max(200).default(25).describe("Máximo de linhas retornadas."),
      },
      annotations: { title: "Vendas por período", ...somenteLeitura },
    },
    async (args) => {
      try { return resposta(vendasPorPeriodo(await carregarDados(), args)); } catch (e) { return erro(e); }
    },
  );

  server.registerTool(
    "curva_abc",
    {
      title: "Curva ABC",
      description: "Classifica os SKUs em A/B/C pelo faturamento acumulado no período (padrão: A até 80%, B até 95%).",
      inputSchema: {
        dias: diasSchema(90, "Período de análise."),
        limite_a: z.number().min(0.1).max(0.99).default(0.8),
        limite_b: z.number().min(0.1).max(0.999).default(0.95),
      },
      annotations: { title: "Curva ABC", ...somenteLeitura },
    },
    async (args) => {
      try { return resposta(curvaAbc(await carregarDados(), args)); } catch (e) { return erro(e); }
    },
  );

  server.registerTool(
    "produtos_parados",
    {
      title: "Produtos parados e excesso",
      description: "Encontra capital parado: SKUs sem giro (parados) ou com cobertura muito alta (excesso). Útil para NÃO comprar e para liquidar.",
      inputSchema: {
        dias: diasSchema(60, "Período de análise."),
        max_vendas: z.number().int().min(0).default(2).describe("Até quantas unidades vendidas conta como 'parado'."),
        cobertura_excesso_dias: z.number().int().min(15).default(120).describe("Acima de quantos dias de cobertura é 'excesso'."),
      },
      annotations: { title: "Produtos parados", ...somenteLeitura },
    },
    async (args) => {
      try { return resposta(produtosParados(await carregarDados(), args)); } catch (e) { return erro(e); }
    },
  );

  server.registerTool(
    "listar_fornecedores",
    {
      title: "Listar fornecedores",
      description: "Fornecedores e suas ofertas por SKU: preço, lead time, pedido mínimo, múltiplo e contato.",
      inputSchema: {
        sku: z.string().optional(),
        fornecedor: z.string().optional().describe("Trecho do nome do fornecedor."),
      },
      annotations: { title: "Listar fornecedores", ...somenteLeitura },
    },
    async (args) => {
      try { return resposta(listarFornecedores(await carregarDados(), args)); } catch (e) { return erro(e); }
    },
  );

  server.registerTool(
    "status_dados",
    {
      title: "Status dos dados",
      description: "Mostra de onde os dados vêm, a data de referência usada como 'hoje' e quantos registros foram carregados. Pode forçar recarga.",
      inputSchema: { recarregar: z.boolean().default(false).describe("Ignorar o cache de 5 min e reler as planilhas.") },
      annotations: { title: "Status dos dados", ...somenteLeitura },
    },
    async ({ recarregar }) => {
      try {
        const b = await carregarDados(recarregar);
        const datas = b.vendas.map((v) => v.data).sort();
        return resposta({
          versao: VERSAO,
          origem: b.origem,
          data_referencia: b.hoje,
          vendas: { registros: b.vendas.length, de: datas[0] ?? null, ate: datas.at(-1) ?? null },
          skus_em_estoque: b.estoque.length,
          ofertas_de_fornecedores: b.fornecedores.length,
        });
      } catch (e) { return erro(e); }
    },
  );

  server.registerPrompt(
    "analise-de-compras",
    {
      title: "Análise de compras (Alfred)",
      description: "Gera a lista de compras da semana em markdown, pronta para o setor de compras.",
      argsSchema: {
        dias_analise: z.string().optional().describe("Janela de vendas em dias (padrão 30)."),
        cobertura_dias: z.string().optional().describe("Dias que a compra deve cobrir (padrão 30)."),
      },
    },
    ({ dias_analise, cobertura_dias }) => ({
      messages: [
        {
          role: "user",
          content: {
            type: "text",
            text: `Você é o Alfred, analista de compras de um e-commerce (Mercado Livre + Shopee, estoque compartilhado).

1. Chame \`status_dados\` para confirmar a data de referência.
2. Chame \`sugerir_reposicao\` com dias_analise=${Number(dias_analise) || 30} e cobertura_dias=${Number(cobertura_dias) || 30}.
3. Chame \`produtos_parados\` para saber o que NÃO comprar.
4. Se ajudar a priorizar, chame \`curva_abc\`.

Depois escreva, em markdown:
- **Resumo executivo** (3–5 linhas): investimento total, nº de itens críticos, maior risco.
- **Lista de compras** agrupada por fornecedor: tabela com Prioridade | SKU | Produto | Qtd | Preço un. | Total | Chegada | Observação.
- **Alertas**: rupturas previstas antes da chegada, tendências fortes (±30%), itens sem fornecedor, lotes que ficaram muito acima da necessidade.
- **Não comprar / liquidar**: capital parado.

Regras: use exatamente os números das tools (não recalcule); seja direto; lembre que é uma sugestão para aprovação humana.`,
          },
        },
      ],
    }),
  );

  return server;
}
