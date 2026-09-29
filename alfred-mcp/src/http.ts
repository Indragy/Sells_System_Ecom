/**
 * Handler HTTP (Streamable HTTP, modo stateless) — usado na Vercel e no servidor local de teste.
 * Autenticação: header "Authorization: Bearer <ALFRED_TOKEN>" ou "?key=<ALFRED_TOKEN>" na URL.
 */
import type { IncomingMessage, ServerResponse } from "node:http";
import { timingSafeEqual } from "node:crypto";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";
import { criarServidor } from "./server.js";

function tokenValido(req: IncomingMessage): boolean {
  const esperado = process.env.ALFRED_TOKEN;
  if (!esperado) return process.env.ALFRED_ALLOW_NO_AUTH === "true";
  const auth = req.headers.authorization ?? "";
  const doHeader = auth.startsWith("Bearer ") ? auth.slice(7).trim() : "";
  const daUrl = new URL(req.url ?? "/", "http://x").searchParams.get("key") ?? "";
  const recebido = doHeader || daUrl;
  const a = Buffer.from(recebido);
  const b = Buffer.from(esperado);
  return a.length === b.length && timingSafeEqual(a, b);
}

function json(res: ServerResponse, status: number, corpo: unknown) {
  res.statusCode = status;
  res.setHeader("Content-Type", "application/json");
  res.end(JSON.stringify(corpo));
}

export async function tratarRequisicaoMcp(req: IncomingMessage & { body?: unknown }, res: ServerResponse, corpo?: unknown) {
  if (!tokenValido(req)) {
    return json(res, 401, { jsonrpc: "2.0", error: { code: -32001, message: "Não autorizado: token inválido ou ausente." }, id: null });
  }
  if (req.method !== "POST") {
    // Modo stateless: sem stream GET nem sessões para encerrar.
    res.setHeader("Allow", "POST");
    return json(res, 405, { jsonrpc: "2.0", error: { code: -32000, message: "Método não permitido. Use POST." }, id: null });
  }

  const server = criarServidor();
  const transport = new StreamableHTTPServerTransport({ sessionIdGenerator: undefined, enableJsonResponse: true });
  res.on("close", () => {
    void transport.close();
    void server.close();
  });
  try {
    await server.connect(transport);
    await transport.handleRequest(req, res, corpo ?? req.body);
  } catch (e) {
    console.error("Erro no /mcp:", e);
    if (!res.headersSent) json(res, 500, { jsonrpc: "2.0", error: { code: -32603, message: "Erro interno" }, id: null });
  }
}
