/**
 * Cálculos determinísticos do Alfred. Toda conta fica aqui, em código —
 * o LLM só interpreta, prioriza e escreve o relatório.
 */
import type { BaseDados, ItemEstoque, OfertaFornecedor, Venda } from "./dados.js";

const r2 = (n: number) => Math.round(n * 100) / 100;
const r1 = (n: number) => Math.round(n * 10) / 10;

export function somarDias(iso: string, dias: number): string {
  const d = new Date(`${iso}T12:00:00Z`);
  d.setUTCDate(d.getUTCDate() + dias);
  return d.toISOString().slice(0, 10);
}

/** Vendas dentro da janela (hoje - dias, hoje]. */
export function vendasNaJanela(base: BaseDados, dias: number, filtro?: { canal?: string; sku?: string }): Venda[] {
  const inicio = somarDias(base.hoje, -dias);
  return base.vendas.filter(
    (v) =>
      v.data > inicio &&
      v.data <= base.hoje &&
      (!filtro?.canal || v.canal === filtro.canal) &&
      (!filtro?.sku || v.sku === filtro.sku.toUpperCase()),
  );
}

function qtdPorSku(vendas: Venda[]): Map<string, number> {
  const m = new Map<string, number>();
  for (const v of vendas) m.set(v.sku, (m.get(v.sku) ?? 0) + v.quantidade);
  return m;
}

// ---------------- Vendas ----------------

export type Agrupamento = "sku" | "canal" | "categoria" | "dia";

export function vendasPorPeriodo(
  base: BaseDados,
  p: { dias: number; canal?: string; sku?: string; agrupar_por: Agrupamento; limite: number },
) {
  const vendas = vendasNaJanela(base, p.dias, { canal: p.canal, sku: p.sku });
  const nomes = new Map(base.estoque.map((e) => [e.sku, e]));
  const grupos = new Map<string, { unidades: number; faturamento: number; pedidos: Set<string> }>();
  for (const v of vendas) {
    const chave =
      p.agrupar_por === "sku" ? v.sku
      : p.agrupar_por === "canal" ? v.canal
      : p.agrupar_por === "dia" ? v.data
      : nomes.get(v.sku)?.categoria ?? "Sem categoria";
    const g = grupos.get(chave) ?? { unidades: 0, faturamento: 0, pedidos: new Set<string>() };
    g.unidades += v.quantidade;
    g.faturamento += v.quantidade * v.preco_unitario;
    g.pedidos.add(v.pedido_id);
    grupos.set(chave, g);
  }
  let linhas = [...grupos.entries()].map(([chave, g]) => ({
    [p.agrupar_por]: chave,
    ...(p.agrupar_por === "sku" ? { nome: nomes.get(chave)?.nome ?? "?" } : {}),
    unidades: g.unidades,
    pedidos: g.pedidos.size,
    faturamento: r2(g.faturamento),
    media_unidades_dia: r2(g.unidades / p.dias),
  }));
  linhas = p.agrupar_por === "dia"
    ? linhas.sort((a, b) => String((a as Record<string, unknown>).dia).localeCompare(String((b as Record<string, unknown>).dia)))
    : linhas.sort((a, b) => b.faturamento - a.faturamento);
  const totalUn = vendas.reduce((s, v) => s + v.quantidade, 0);
  const totalFat = vendas.reduce((s, v) => s + v.quantidade * v.preco_unitario, 0);
  return {
    periodo: { de: somarDias(base.hoje, -p.dias + 1), ate: base.hoje, dias: p.dias },
    filtros: { canal: p.canal ?? "todos", sku: p.sku ?? "todos" },
    totais: { unidades: totalUn, faturamento: r2(totalFat), ticket_medio_item: totalUn ? r2(totalFat / totalUn) : 0 },
    grupos_exibidos: Math.min(p.limite, linhas.length),
    grupos_total: linhas.length,
    linhas: linhas.slice(0, p.limite),
  };
}

// ---------------- Estoque ----------------

/** Métricas de giro por SKU (canais somados, pois o estoque é compartilhado). */
export function metricasSku(base: BaseDados, item: ItemEstoque, diasAnalise: number) {
  const vendas = vendasNaJanela(base, diasAnalise, { sku: item.sku });
  const total = vendas.reduce((s, v) => s + v.quantidade, 0);
  const porCanal: Record<string, number> = {};
  for (const v of vendas) porCanal[v.canal] = (porCanal[v.canal] ?? 0) + v.quantidade;

  const meio = somarDias(base.hoje, -Math.floor(diasAnalise / 2));
  const recente = vendas.filter((v) => v.data > meio).reduce((s, v) => s + v.quantidade, 0);
  const anterior = total - recente;
  const tendencia = anterior > 0 ? r1(((recente - anterior) / anterior) * 100) : null;

  const vendaDia = total / diasAnalise;
  const cobAtual = vendaDia > 0 ? item.estoque_atual / vendaDia : Infinity;
  const cobTotal = vendaDia > 0 ? (item.estoque_atual + item.estoque_em_transito) / vendaDia : Infinity;
  return {
    vendidos_periodo: total,
    vendidos_por_canal: porCanal,
    venda_media_dia: r2(vendaDia),
    tendencia_pct: tendencia,
    cobertura_dias_atual: Number.isFinite(cobAtual) ? r1(cobAtual) : null,
    cobertura_dias_com_transito: Number.isFinite(cobTotal) ? r1(cobTotal) : null,
  };
}

export function consultarEstoque(base: BaseDados, p: { busca?: string; dias_analise: number; cobertura_maxima_dias?: number }) {
  const termo = p.busca?.trim().toLowerCase();
  const itens = base.estoque
    .filter((e) => !termo || e.sku.toLowerCase().includes(termo) || e.nome.toLowerCase().includes(termo) || e.categoria.toLowerCase().includes(termo))
    .map((e) => ({
      sku: e.sku,
      nome: e.nome,
      categoria: e.categoria,
      estoque_atual: e.estoque_atual,
      em_transito: e.estoque_em_transito,
      valor_em_estoque: r2(e.estoque_atual * e.custo_medio),
      ...metricasSku(base, e, p.dias_analise),
    }))
    .filter((e) => p.cobertura_maxima_dias === undefined || (e.cobertura_dias_com_transito ?? Infinity) <= p.cobertura_maxima_dias)
    .sort((a, b) => (a.cobertura_dias_com_transito ?? 1e9) - (b.cobertura_dias_com_transito ?? 1e9));
  return {
    data_referencia: base.hoje,
    dias_analise: p.dias_analise,
    itens_encontrados: itens.length,
    valor_total_em_estoque: r2(itens.reduce((s, i) => s + i.valor_em_estoque, 0)),
    itens,
  };
}

// ---------------- Curva ABC ----------------

export function curvaAbc(base: BaseDados, p: { dias: number; limite_a: number; limite_b: number }) {
  const vendas = vendasNaJanela(base, p.dias);
  const fat = new Map<string, number>();
  for (const v of vendas) fat.set(v.sku, (fat.get(v.sku) ?? 0) + v.quantidade * v.preco_unitario);
  for (const e of base.estoque) if (!fat.has(e.sku)) fat.set(e.sku, 0);
  const total = [...fat.values()].reduce((s, x) => s + x, 0);
  const nomes = new Map(base.estoque.map((e) => [e.sku, e.nome]));
  let acumulado = 0;
  const itens = [...fat.entries()]
    .sort((a, b) => b[1] - a[1])
    .map(([sku, f]) => {
      const antes = acumulado;
      acumulado += f;
      const classe = total === 0 || f === 0 ? "C" : antes / total < p.limite_a ? "A" : antes / total < p.limite_b ? "B" : "C";
      return { sku, nome: nomes.get(sku) ?? "?", faturamento: r2(f), participacao_pct: total ? r2((f / total) * 100) : 0, acumulado_pct: total ? r2((acumulado / total) * 100) : 0, classe };
    });
  const resumo = (["A", "B", "C"] as const).map((c) => {
    const g = itens.filter((i) => i.classe === c);
    return { classe: c, skus: g.length, faturamento: r2(g.reduce((s, i) => s + i.faturamento, 0)) };
  });
  return { periodo_dias: p.dias, data_referencia: base.hoje, faturamento_total: r2(total), resumo, itens };
}

// ---------------- Produtos parados / excesso ----------------

export function produtosParados(base: BaseDados, p: { dias: number; max_vendas: number; cobertura_excesso_dias: number }) {
  const qtd = qtdPorSku(vendasNaJanela(base, p.dias));
  const itens = base.estoque
    .filter((e) => e.estoque_atual > 0)
    .map((e) => {
      const vendidos = qtd.get(e.sku) ?? 0;
      const vendaDia = vendidos / p.dias;
      const cobertura = vendaDia > 0 ? e.estoque_atual / vendaDia : null;
      const motivo = vendidos <= p.max_vendas ? "parado" : cobertura !== null && cobertura > p.cobertura_excesso_dias ? "excesso" : null;
      return { sku: e.sku, nome: e.nome, estoque_atual: e.estoque_atual, vendidos_periodo: vendidos, cobertura_dias: cobertura === null ? null : r1(cobertura), capital_parado: r2(e.estoque_atual * e.custo_medio), motivo };
    })
    .filter((i) => i.motivo !== null)
    .sort((a, b) => b.capital_parado - a.capital_parado);
  return {
    periodo_dias: p.dias,
    criterios: { parado: `<= ${p.max_vendas} unidades vendidas no período`, excesso: `cobertura > ${p.cobertura_excesso_dias} dias` },
    capital_parado_total: r2(itens.reduce((s, i) => s + i.capital_parado, 0)),
    itens,
  };
}

// ---------------- Reposição ----------------

export type EstrategiaFornecedor = "auto" | "mais_barato" | "mais_rapido";

function arredondarPedido(qtd: number, o: OfertaFornecedor): number {
  const base = Math.max(qtd, o.pedido_minimo);
  return Math.ceil(base / o.multiplo) * o.multiplo;
}

function escolherFornecedor(ofertas: OfertaFornecedor[], estrategia: EstrategiaFornecedor, coberturaTotal: number, seg: number) {
  const barato = [...ofertas].sort((a, b) => a.preco_unitario - b.preco_unitario || a.lead_time_dias - b.lead_time_dias)[0];
  const rapido = [...ofertas].sort((a, b) => a.lead_time_dias - b.lead_time_dias || a.preco_unitario - b.preco_unitario)[0];
  if (estrategia === "mais_barato") return { oferta: barato, motivo: "menor preço" };
  if (estrategia === "mais_rapido") return { oferta: rapido, motivo: "menor prazo" };
  // auto: usa o mais barato se ele chega antes de acabar o estoque; senão o mais rápido.
  if (coberturaTotal >= barato.lead_time_dias + seg) return { oferta: barato, motivo: "menor preço (chega a tempo)" };
  return { oferta: rapido, motivo: rapido === barato ? "único/melhor opção" : "menor prazo (o mais barato não chega a tempo)" };
}

export function sugerirReposicao(
  base: BaseDados,
  p: { dias_analise: number; cobertura_dias: number; estoque_seguranca_dias: number; estrategia_fornecedor: EstrategiaFornecedor; incluir_atencao: boolean; sku?: string },
) {
  const semFornecedor: string[] = [];
  const itens = [];

  for (const e of base.estoque) {
    if (p.sku && e.sku !== p.sku.toUpperCase()) continue;
    const m = metricasSku(base, e, p.dias_analise);
    const vendaDia = m.venda_media_dia;
    if (vendaDia <= 0) continue;

    const ofertas = base.fornecedores.filter((f) => f.sku === e.sku);
    if (ofertas.length === 0) { semFornecedor.push(e.sku); continue; }

    const estoqueTotal = e.estoque_atual + e.estoque_em_transito;
    const cobTotal = estoqueTotal / vendaDia;
    const { oferta, motivo } = escolherFornecedor(ofertas, p.estrategia_fornecedor, cobTotal, p.estoque_seguranca_dias);
    const L = oferta.lead_time_dias;
    const pontoPedido = vendaDia * (L + p.estoque_seguranca_dias);

    let prioridade: "CRITICA" | "ALTA" | "MEDIA" | null = null;
    if (cobTotal < L) prioridade = "CRITICA";
    else if (estoqueTotal <= pontoPedido) prioridade = "ALTA";
    else if (p.incluir_atencao && cobTotal < L + p.estoque_seguranca_dias + 7) prioridade = "MEDIA";
    if (!prioridade) continue;

    // Estoque projetado na chegada (nunca negativo: durante a ruptura não há venda a repor).
    const estoqueNaChegada = Math.max(0, estoqueTotal - vendaDia * L);
    const alvo = vendaDia * (p.estoque_seguranca_dias + p.cobertura_dias);
    const necessidade = Math.max(0, Math.ceil(alvo - estoqueNaChegada));
    const qtd = arredondarPedido(necessidade, oferta);
    const diasAteRuptura = vendaDia > 0 ? e.estoque_atual / vendaDia : Infinity;
    const alternativas = ofertas
      .filter((o) => o !== oferta)
      .map((o) => ({ fornecedor: o.fornecedor, preco_unitario: o.preco_unitario, lead_time_dias: o.lead_time_dias }));

    itens.push({
      prioridade,
      sku: e.sku,
      nome: e.nome,
      categoria: e.categoria,
      estoque_atual: e.estoque_atual,
      em_transito: e.estoque_em_transito,
      venda_media_dia: vendaDia,
      vendidos_por_canal: m.vendidos_por_canal,
      tendencia_pct: m.tendencia_pct,
      cobertura_dias_com_transito: r1(cobTotal),
      data_prevista_ruptura: Number.isFinite(diasAteRuptura) ? somarDias(base.hoje, Math.floor(diasAteRuptura)) : null,
      ponto_de_pedido: Math.ceil(pontoPedido),
      estoque_projetado_na_chegada: Math.floor(estoqueNaChegada),
      dias_sem_estoque_previstos: diasAteRuptura < L ? Math.ceil(L - Math.max(diasAteRuptura, 0)) : 0,
      necessidade_calculada: necessidade,
      quantidade_sugerida: qtd,
      ajuste_lote: qtd !== necessidade ? `arredondado p/ pedido mínimo ${oferta.pedido_minimo} e múltiplo ${oferta.multiplo}` : null,
      fornecedor: oferta.fornecedor,
      contato_fornecedor: oferta.contato,
      motivo_fornecedor: motivo,
      preco_unitario: oferta.preco_unitario,
      lead_time_dias: L,
      chegada_estimada: somarDias(base.hoje, L),
      risco_ruptura_antes_da_chegada: diasAteRuptura < L,
      valor_estimado: r2(qtd * oferta.preco_unitario),
      margem_bruta_unit_estimada: r2(e.preco_venda - oferta.preco_unitario),
      alternativas,
    });
  }

  const ordem = { CRITICA: 0, ALTA: 1, MEDIA: 2 } as const;
  itens.sort((a, b) => ordem[a.prioridade] - ordem[b.prioridade] || a.cobertura_dias_com_transito - b.cobertura_dias_com_transito);

  const porFornecedor = new Map<string, { fornecedor: string; contato: string; itens: number; unidades: number; valor: number }>();
  for (const i of itens) {
    const g = porFornecedor.get(i.fornecedor) ?? { fornecedor: i.fornecedor, contato: i.contato_fornecedor, itens: 0, unidades: 0, valor: 0 };
    g.itens++; g.unidades += i.quantidade_sugerida; g.valor = r2(g.valor + i.valor_estimado);
    porFornecedor.set(i.fornecedor, g);
  }

  return {
    data_referencia: base.hoje,
    parametros: p,
    formula: {
      venda_media_dia: "unidades vendidas (ML + Shopee) no período / dias_analise",
      ponto_de_pedido: "venda_media_dia × (lead_time + estoque_seguranca_dias)",
      estoque_na_chegada: "max(0, estoque_atual + em_transito − venda_media_dia × lead_time)",
      quantidade: "venda_media_dia × (seguranca + cobertura_dias) − estoque_na_chegada, arredondada p/ pedido mínimo e múltiplo",
      prioridade: "CRITICA = cobertura < lead time | ALTA = estoque ≤ ponto de pedido | MEDIA = atinge o ponto de pedido em até 7 dias",
    },
    resumo: {
      itens_para_comprar: itens.length,
      criticos: itens.filter((i) => i.prioridade === "CRITICA").length,
      altos: itens.filter((i) => i.prioridade === "ALTA").length,
      medios: itens.filter((i) => i.prioridade === "MEDIA").length,
      investimento_total: r2(itens.reduce((s, i) => s + i.valor_estimado, 0)),
    },
    por_fornecedor: [...porFornecedor.values()].sort((a, b) => b.valor - a.valor),
    skus_sem_fornecedor: semFornecedor,
    itens,
  };
}

export function listarFornecedores(base: BaseDados, p: { sku?: string; fornecedor?: string }) {
  const nomes = new Map(base.estoque.map((e) => [e.sku, e.nome]));
  const ofertas = base.fornecedores
    .filter((f) => (!p.sku || f.sku === p.sku.toUpperCase()) && (!p.fornecedor || f.fornecedor.toLowerCase().includes(p.fornecedor.toLowerCase())))
    .map((f) => ({ ...f, nome_produto: nomes.get(f.sku) ?? "?" }));
  const fornecedores = [...new Set(ofertas.map((o) => o.fornecedor))].map((nome) => {
    const g = ofertas.filter((o) => o.fornecedor === nome);
    return { fornecedor: nome, contato: g[0].contato, skus_atendidos: g.length, lead_time_medio_dias: r1(g.reduce((s, o) => s + o.lead_time_dias, 0) / g.length) };
  });
  return { fornecedores, ofertas };
}
