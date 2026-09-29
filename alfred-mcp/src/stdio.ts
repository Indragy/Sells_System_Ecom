#!/usr/bin/env node
/** Entrada stdio — usada pelo Claude Desktop / Claude Code rodando local. */
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { criarServidor } from "./server.js";

const server = criarServidor();
await server.connect(new StdioServerTransport());
// stdout é o canal do protocolo: logs vão sempre para stderr.
console.error("Alfred MCP (stdio) pronto.");
