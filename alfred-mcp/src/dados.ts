/**
 * Camada de dados do Alfred.
 * Hoje lê 3 planilhas CSV (arquivo local ou URL). Para trocar por Upseller,
 * API do Mercado Livre/Shopee ou Supabase, basta criar outra função que
 * devolva o mesmo objeto `BaseDados` — o resto do servidor não muda.
 */
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

export type Canal = "mercado_livre" | "shopee" | string;

export interface Venda {
  data: string; // AAAA-MM-DD
  pedido_id: string;
  canal: Canal;
  sku: string;
  quantidade: number;
  preco_unitario: number;
}

export interface ItemEstoque {
  sku: string;
  nome: string;
  categoria: string;
  estoque_atual: number;
  estoque_em_transito: number;
  custo_medio: number;
  preco_venda: number;
}

export interface OfertaFornecedor {
  fornecedor: string;
  contato: string;
  sku: string;
  preco_unitario: number;
  lead_time_dias: number;
  pedido_minimo: number;
  multiplo: number;
}

export interface BaseDados {
  vendas: Venda[];
  estoque: ItemEstoque[];
  fornecedores: OfertaFornecedor[];
  /** Data usada como "hoje" nas análises (AAAA-MM-DD). */
  hoje: string;
  origem: string;
}

// ---------- CSV ----------

/** Parser CSV simples com suporte a aspas, vírgula ou ponto-e-vírgula. */
export function parseCsv(texto: string): Record<string, string>[] {
  const t = texto.replace(/^﻿/, "");
  const primeiraLinha = t.split(/\r?\n/, 1)[0] ?? "";
  const sep = (primeiraLinha.match(/;/g)?.length ?? 0) > (primeiraLinha.match(/,/g)?.length ?? 0) ? ";" : ",";
  const linhas: string[][] = [];
  let campo = "";
  let linha: string[] = [];
  let aspas = false;
  for (let i = 0; i < t.length; i++) {
    const c = t[i];
    if (aspas) {
      if (c === '"' && t[i + 1] === '"') { campo += '"'; i++; }
      else if (c === '"') aspas = false;
      else campo += c;
    } else if (c === '"') aspas = true;
    else if (c === sep) { linha.push(campo); campo = ""; }
    else if (c === "\n" || c === "\r") {
      if (c === "\r" && t[i + 1] === "\n") i++;
      linha.push(campo); campo = "";
      if (linha.some((v) => v.trim() !== "")) linhas.push(linha);
      linha = [];
    } else campo += c;
  }
  linha.push(campo);
  if (linha.some((v) => v.trim() !== "")) linhas.push(linha);

  const [cab, ...resto] = linhas;
  if (!cab) return [];
  const chaves = cab.map((h) => normalizarChave(h));
  return resto.map((l) => Object.fromEntries(chaves.map((k, i) => [k, (l[i] ?? "").trim()])));
}

function normalizarChave(h: string): string {
  return h.trim().toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/\s+/g, "_");
}

/** Aceita "1234.56", "1.234,56", "1234,56" e "R$ 12,90". */
export function num(v: string | undefined): number {
  if (!v) return 0;
  let s = v.replace(/[^\d,.-]/g, "");
  if (s.includes(",") && s.includes(".")) s = s.replace(/\./g, "").replace(",", ".");
  else if (s.includes(",")) s = s.replace(",", ".");
  const n = Number(s);
  return Number.isFinite(n) ? n : 0;
}

/** Aceita AAAA-MM-DD e DD/MM/AAAA. */
function data(v: string): string {
  const br = v.match(/^(\d{2})\/(\d{2})\/(\d{4})/);
  if (br) return `${br[3]}-${br[2]}-${br[1]}`;
  return v.slice(0, 10);
}

function normalizarCanal(v: string): Canal {
  const s = normalizarChave(v).replace(/-/g, "_");
  if (s.includes("mercado") || s === "ml" || s === "meli") return "mercado_livre";
  if (s.includes("shopee")) return "shopee";
  return s;
}

// ---------- Carregamento ----------

function pastaDados(): string {
  if (process.env.DATA_DIR) return path.resolve(process.env.DATA_DIR);
  const aquiDir = path.dirname(fileURLToPath(import.meta.url));
  const candidatos = [path.resolve(aquiDir, "../data"), path.resolve(process.cwd(), "data")];
  return candidatos.find((p) => existsSync(path.join(p, "estoque.csv"))) ?? candidatos[0];
}

async function lerTexto(nome: "vendas" | "estoque" | "fornecedores"): Promise<{ texto: string; origem: string }> {
  const url = process.env[`${nome.toUpperCase()}_CSV_URL`];
  if (url) {
    const r = await fetch(url);
    if (!r.ok) throw new Error(`Falha ao baixar ${nome} (${r.status}) de ${url}`);
    return { texto: await r.text(), origem: "url" };
  }
  const arquivo = path.join(pastaDados(), `${nome}.csv`);
  if (!existsSync(arquivo)) throw new Error(`Arquivo não encontrado: ${arquivo}`);
  return { texto: readFileSync(arquivo, "utf-8"), origem: "arquivo" };
}

const CACHE_MS = 5 * 60 * 1000;
let cache: { em: number; base: BaseDados } | null = null;

export async function carregarDados(forcar = false): Promise<BaseDados> {
  if (!forcar && cache && Date.now() - cache.em < CACHE_MS) return cache.base;

  const [v, e, f] = await Promise.all([lerTexto("vendas"), lerTexto("estoque"), lerTexto("fornecedores")]);

  const vendas: Venda[] = parseCsv(v.texto)
    .filter((r) => r.sku && r.data)
    .map((r) => ({
      data: data(r.data),
      pedido_id: r.pedido_id ?? "",
      canal: normalizarCanal(r.canal ?? ""),
      sku: r.sku.toUpperCase(),
      quantidade: num(r.quantidade),
      preco_unitario: num(r.preco_unitario),
    }));

  const estoque: ItemEstoque[] = parseCsv(e.texto)
    .filter((r) => r.sku)
    .map((r) => ({
      sku: r.sku.toUpperCase(),
      nome: r.nome ?? r.sku,
      categoria: r.categoria ?? "Sem categoria",
      estoque_atual: num(r.estoque_atual),
      estoque_em_transito: num(r.estoque_em_transito),
      custo_medio: num(r.custo_medio),
      preco_venda: num(r.preco_venda),
    }));

  const fornecedores: OfertaFornecedor[] = parseCsv(f.texto)
    .filter((r) => r.sku && r.fornecedor)
    .map((r) => ({
      fornecedor: r.fornecedor,
      contato: r.contato ?? "",
      sku: r.sku.toUpperCase(),
      preco_unitario: num(r.preco_unitario),
      lead_time_dias: Math.max(0, num(r.lead_time_dias)),
      pedido_minimo: Math.max(1, num(r.pedido_minimo) || 1),
      multiplo: Math.max(1, num(r.multiplo) || 1),
    }));

  const ultimaVenda = vendas.reduce((m, x) => (x.data > m ? x.data : m), "");
  const hoje = process.env.DATA_REFERENCIA || ultimaVenda || new Date().toISOString().slice(0, 10);

  const base: BaseDados = { vendas, estoque, fornecedores, hoje, origem: [v.origem, e.origem, f.origem].join("/") };
  cache = { em: Date.now(), base };
  return base;
}
