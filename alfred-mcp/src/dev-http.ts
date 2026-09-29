/** Servidor HTTP local para testar o modo remoto: npm run dev:http  →  http://localhost:3333/mcp */
import { createServer } from "node:http";
import { tratarRequisicaoMcp } from "./http.js";

const porta = Number(process.env.PORT ?? 3333);

createServer(async (req, res) => {
  const caminho = new URL(req.url ?? "/", "http://x").pathname;
  if (caminho !== "/mcp" && caminho !== "/api/mcp") {
    res.statusCode = 404;
    return res.end("Use /mcp");
  }
  let corpo: unknown;
  if (req.method === "POST") {
    const partes: Buffer[] = [];
    for await (const p of req) partes.push(p as Buffer);
    const texto = Buffer.concat(partes).toString("utf-8");
    try { corpo = texto ? JSON.parse(texto) : undefined; } catch { corpo = undefined; }
  }
  await tratarRequisicaoMcp(req, res, corpo);
}).listen(porta, () => console.error(`Alfred MCP (HTTP) em http://localhost:${porta}/mcp`));
