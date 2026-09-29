/**
 * Teste ponta a ponta com um cliente MCP real.
 *   npm run testar                         → testa via stdio (dist/stdio.js)
 *   npm run testar -- http://host/mcp TOKEN → testa um servidor HTTP
 */
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
import { StreamableHTTPClientTransport } from "@modelcontextprotocol/sdk/client/streamableHttp.js";

const [url, token] = process.argv.slice(2);
const transport = url
  ? new StreamableHTTPClientTransport(new URL(url), { requestInit: { headers: { Authorization: `Bearer ${token ?? ""}` } } })
  : new StdioClientTransport({ command: "node", args: ["dist/stdio.js"] });

const client = new Client({ name: "teste-alfred", version: "1.0.0" });
await client.connect(transport);

const { tools } = await client.listTools();
console.log("Tools:", tools.map((t) => t.name).join(", "));
const { prompts } = await client.listPrompts();
console.log("Prompts:", prompts.map((p) => p.name).join(", "));

const chamar = async (name: string, args: Record<string, unknown> = {}) => {
  const r = await client.callTool({ name, arguments: args });
  const texto = (r.content as { type: string; text: string }[])[0].text;
  if (r.isError) throw new Error(texto);
  return JSON.parse(texto);
};

console.log("\nstatus_dados:", await chamar("status_dados"));
const rep = await chamar("sugerir_reposicao");
console.log("\nsugerir_reposicao.resumo:", rep.resumo);
console.log("por_fornecedor:", rep.por_fornecedor);
for (const i of rep.itens)
  console.log(`  ${i.prioridade.padEnd(7)} ${i.sku.padEnd(12)} est=${i.estoque_atual}+${i.em_transito} v/dia=${i.venda_media_dia} cob=${i.cobertura_dias_com_transito}d → ${i.quantidade_sugerida} un @ ${i.fornecedor} (${i.motivo_fornecedor}) R$${i.valor_estimado}`);
const abc = await chamar("curva_abc");
console.log("\ncurva_abc.resumo:", abc.resumo);
const par = await chamar("produtos_parados");
console.log("produtos_parados:", par.itens.map((i: any) => `${i.sku}(${i.motivo}, R$${i.capital_parado})`).join(", "));
const vend = await chamar("vendas_por_periodo", { agrupar_por: "canal" });
console.log("vendas por canal:", vend.linhas);
const est = await chamar("consultar_estoque", { busca: "iphone" });
console.log("busca 'iphone':", est.itens.map((i: any) => i.sku));
const forn = await chamar("listar_fornecedores", { sku: "FON-BT-001" });
console.log("fornecedores FON-BT-001:", forn.ofertas.length);
const pr = await client.getPrompt({ name: "analise-de-compras", arguments: { dias_analise: "45" } });
console.log("prompt ok:", (pr.messages[0].content as any).text.includes("dias_analise=45"));

await client.close();
console.log("\n✅ Todos os testes passaram.");
