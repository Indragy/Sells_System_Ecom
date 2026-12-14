// Gera os 12 slides (mesmo conteúdo do Figma) em PNG e PDF, e os 3 diagramas em SVG/PNG.
// Uso: node montar_slides.js <saida> <caminho/do/mermaid.min.js>
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const SAIDA = path.resolve(process.argv[2] || "saida");
const MERMAID = process.argv[3];
const GRAF = path.resolve(__dirname, "../visual/graficos");
const DIAG = path.resolve(__dirname, "diagramas");
const LEG = "Sólido = MEDIDO/LIDO · hachurado ou tracejado = HIPÓTESE/SIMULADO. Avaliação de 07/12/2026 (commit 68f317d); mudanças de 09/12 não reavaliadas.";
const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;");
const img = (n) => `file://${GRAF}/${n}.png`;

function base(num, corpo, faixa = "#257de0") {
  return `<section class="s"><div class="faixa" style="background:${faixa}"></div>
  <div class="rot">ALFRED IA · AVALIAÇÃO COMERCIAL · ${String(num).padStart(2, "0")}/12</div>${corpo}</section>`;
}
const blocos = (lista) => lista.map(([c, t, cor]) =>
  `<div class="bl"><div class="cab" style="color:${cor || "#666"}">${esc(c.toUpperCase())}</div><div class="tx">${esc(t)}</div></div>`).join("");
const rod = (t) => `<div class="rod">${esc(t)}</div>`;

function grafico(num, topico, nome, mostra, concl, limite) {
  return base(num, `<h1>${esc(topico)}</h1><div class="g1"><img src="${img(nome)}"></div>
  <div class="lat">${blocos([["O que mostra", mostra], ["Conclusão", concl, "#1a1a1a"], ["Limitação do dado", limite, "#dc3c3d"]])}</div>${rod(LEG)}`);
}
function duplo(num, topico, a, b, textos) {
  return base(num, `<h1>${esc(topico)}</h1><div class="g2"><img src="${img(a)}"><img src="${img(b)}"></div>
  <div class="tres">${blocos(textos)}</div>${rod(LEG)}`);
}

const slides = [
  base(1, `<div class="sup">Veredito do comitê</div><div class="inapto">INAPTO</div>
  <div class="frase">Nota geral 33 de 100. Não pode vender nem rodar piloto pago hoje.</div>
  <div class="kpis">${[["0 de 15", "portões de aptidão passaram", 1], ["7 de 7", "bloqueantes seguem abertos", 1], ["3 / 10", "Aprendizado, o pilar mais fraco"], ["~5 semanas", "para ficar apto (1 pessoa, HIPÓTESE)"]]
    .map(([v, d, r]) => `<div class="kpi"><b style="color:${r ? "#dc3c3d" : "#1a1a1a"}">${v}</b><span>${d}</span></div>`).join("")}</div>
  <div class="pil">Pilares (0–10, LIDO): Orquestração 6 · Memória 5 · Conhecimento 5 · Aprendizado 3</div>
  ${rod("Fonte: 00_VEREDITO.md e 02_portoes_aptidao.md. " + LEG)}`, "#dc3c3d"),
  grafico(2, "Pilares", "01_radar_pilares", "Nota de cada um dos 4 pilares contra a meta 7 para vender.",
    "Nenhum pilar chega a 7. Aprendizado (3) é o pior: a sazonalidade anual nunca entra na compra.",
    "Meta 7 e notas dos subcritérios são regra da avaliação (HIPÓTESE)."),
  grafico(3, "Portões de aptidão", "02_portoes", "Os 15 portões com status e se bloqueiam a venda.",
    "0 de 15 passaram. Os 7 bloqueantes impedem até o piloto controlado.",
    "Status de 07/12. G4 e G5 tiveram correções em 09/12 que ainda não foram reavaliadas."),
  base(4, `<h1>Os 7 bloqueios que impedem o piloto</h1><div class="cards">${[
    ["G9", "Cálculos e previsão", "Previsão perde para a média móvel em venda estável e sazonal.", 1],
    ["G4", "Custo de IA limitado", "Teto furável e sem teto global (parte corrigida em 09/12; falha aberta).", 1],
    ["G2", "Deploy com rollback", "Nenhum deploy comprovado.", 1],
    ["G8", "LGPD", "Política sem controlador nem DPO.", 1],
    ["G11", "Valor em 1 a 3 lojas reais", "Nenhum dado de loja real.", 1],
    ["G1", "Isolamento em banco real", "Supabase real nunca testado.", 0],
    ["G3", "Cobrança por assinatura", "Stripe real nunca exercitado.", 0]]
    .map(([g, n, e, f]) => `<div class="card" style="border-color:${f ? "#dc3c3d" : "#fbb315"}"><b>${g}</b>
      <i style="color:${f ? "#dc3c3d" : "#666"}">${f ? "✕ FALHOU" : "? NÃO VERIFICADO"}</i><h3>${esc(n)}</h3><p>${esc(e)}</p></div>`).join("")}
    <div class="card ordem"><h3>Ordem sugerida</h3><p>1) G9 previsão<br>2) G4 custo de IA<br>3) G2 e G1 deploy e banco<br>4) G3 Stripe teste<br>5) G8 LGPD<br>6) G11 lojas reais</p></div></div>
    ${rod("Fonte: portoes.csv (LIDO de 02_portoes_aptidao.md, 07/12/2026). A tabela marca 7 bloqueantes; o texto do relatório cita 8.")}`, "#dc3c3d"),
  grafico(5, "Previsão contra baseline", "03_backtest_wape",
    "Erro da previsão (WAPE) do Alfred contra média móvel e ano anterior, por classe de venda.",
    "O Alfred perde para a média móvel em venda estável e sazonal; só vence em venda intermitente.",
    "Medido em dados sintéticos (45 linhas). Nenhuma loja real."),
  duplo(6, "Carga e custo de IA", "04_carga", "05_custo_ia", [
    ["Carga (MEDIDO, IA simulada)", "Uma instância passa de 60 s com 10 usuários simultâneos: os pedidos fazem fila e terminam juntos. Com 100, 627 s.", "#1a1a1a"],
    ["Custo de IA", "O teto padrão de US$ 2/dia expõe cerca de R$ 990 mil/mês com 3.000 contas; o teto por plano reduz para 1/5.", "#1a1a1a"],
    ["Limitação do dado", "Carga local, sem a Vercel real. Nenhuma chamada real de IA medida: custo por mensagem é HIPÓTESE.", "#dc3c3d"]]),
  duplo(7, "Unit economics e sensibilidade", "06_cascata_margem", "07_tornado_sensibilidade", [
    ["Margem", "Depois da correção do prompt, o Essencial fica com cerca de 1/3 do preço e o Pro com 2/3.", "#1a1a1a"],
    ["Sensibilidade", "IA em dobro tira 7 p.p. do Essencial; churn ou CAC em dobro o deixam com LTV/CAC abaixo de 1.", "#1a1a1a"],
    ["Limitação do dado", "Preço, uso de IA, suporte, churn e CAC são premissas. Nada foi cobrado de cliente real.", "#dc3c3d"]]),
  grafico(8, "Roadmap para ficar apto", "11_gantt_roadmap",
    "Os 14 itens em série para ficar apto, com o portão que cada um destrava, e os 3 degraus de escala.",
    "Piloto em cerca de 3 semanas e venda em cerca de 5 semanas (12/01/2027), com 1 pessoa. Itens 4 e 5 feitos em 09/12.",
    "Datas e durações dos degraus são HIPÓTESE. Jurídico e lojistas não estão no prazo."),
  grafico(9, "Escala: 100 a 50 mil assinantes", "08_projecao_mrr",
    "Assinantes por mês em 3 cenários de crescimento líquido (8%, 15% e 25% ao mês), com faixa de ±30%.",
    "Só o otimista chega a 50 mil (mês 39). O base fica em 43.840 e o conservador em 1.013 no mês 60.",
    "100% HIPÓTESE: nenhum cliente pagante para calibrar. Não usar como previsão."),
  grafico(10, "Gargalos por degrau", "09_gargalos_escala",
    "O primeiro gargalo técnico de cada degrau, de 100 a 50 mil assinantes.",
    "O degrau de 100 já esbarra no limite de 60 s sem fila (medido). Fila assíncrona vem antes de crescer.",
    "Só o primeiro degrau tem medição; os demais são hipóteses a testar."),
  grafico(11, "Riscos", "10_matriz_risco", "Os 9 riscos nomeados por probabilidade e impacto.",
    "Mais altos: previsão pior que a do ERP do cliente, ERP lançar recurso igual e instabilidade sob carga.",
    "Probabilidade e impacto são julgamento da avaliação (HIPÓTESE)."),
  base(12, `<h1>Próximas 72 horas</h1><div class="passos">${[
    ["Até 10/12", "Fechar a falha aberta do teto de IA: reforço de evento ainda fura o teto (payload_analise.py:519-520). Destrava G4."],
    ["Até 11/12", "Previsão com tendência e sazonalidade e escolha do método por SKU pelo menor erro recente. Rodar o backtest de novo. Destrava G9."],
    ["Até 12/12", "Deploy de preview com rollback documentado e teste de isolamento num branch do Supabase. Destrava G2 e G1."],
    ["Em paralelo", "Convidar 3 lojistas para ceder dados autorizados e cronometrar a ativação sem ajuda. Prepara G11 e mede o funil."]]
    .map(([q, t], i) => `<div class="passo"><b>${i + 1}</b><div><i>${q.toUpperCase()}</i><p>${esc(t)}</p></div></div>`).join("")}</div>
    <div class="funil"><img src="${img("12_funil_ativacao")}"><div class="cab" style="color:#dc3c3d">LIMITAÇÃO DO DADO</div>
    <div class="tx">Nenhuma etapa do funil foi medida: não há usuário real. O abandono provável na planilha de fornecedores é HIPÓTESE.</div></div>
    ${rod("Fonte: 04_plano_ficar_apto.md e roadmap.csv (datas HIPÓTESE). " + LEG)}`, "#dc3c3d"),
];

const CSS = `*{box-sizing:border-box;margin:0}body{font-family:Inter,system-ui,'DejaVu Sans',sans-serif;color:#1a1a1a}
.s{position:relative;width:1920px;height:1080px;background:#faf9f6;overflow:hidden;page-break-after:always}
.faixa{position:absolute;left:0;top:0;width:16px;height:1080px}.rot{position:absolute;left:120px;top:56px;font:600 20px Inter,sans-serif;color:#666}
h1{position:absolute;left:120px;top:92px;font-size:44px}.rod{position:absolute;left:120px;top:1010px;width:1680px;font-size:16px;color:#666}
.g1{position:absolute;left:120px;top:200px;width:1180px;height:760px}.g1 img{max-width:1180px;max-height:760px;border:1px solid #d9d9d4;background:#fff}
.lat{position:absolute;left:1380px;top:200px;width:420px}.bl{margin-bottom:40px}.cab{font-weight:600;font-size:18px;margin-bottom:10px}.tx{font-size:24px;line-height:1.3}
.g2{position:absolute;left:120px;top:190px;display:flex;gap:40px}.g2 img{width:820px;border:1px solid #d9d9d4;background:#fff}
.tres{position:absolute;left:120px;top:720px;display:flex;gap:40px}.tres .bl{width:530px}.tres .tx{font-size:22px}
.sup{position:absolute;left:120px;top:150px;font:600 28px Inter,sans-serif;color:#666}.inapto{position:absolute;left:112px;top:180px;font-weight:700;font-size:220px;color:#dc3c3d}
.frase{position:absolute;left:120px;top:480px;width:1100px;font-size:40px}.kpis{position:absolute;left:120px;top:660px;display:flex;gap:30px}
.kpi{width:400px;height:220px;background:#fff;border:1px solid #d9d9d4;border-radius:16px;padding:36px 32px}.kpi b{display:block;font-size:56px}.kpi span{display:block;margin-top:20px;font-size:22px;color:#666}
.pil{position:absolute;left:120px;top:920px;font-size:24px}.cards{position:absolute;left:120px;top:220px;display:grid;grid-template-columns:repeat(4,400px);gap:30px}
.card{height:330px;background:#fff;border:2px solid;border-radius:16px;padding:28px 32px}.card b{font-size:48px;display:block}.card i{font-style:normal;font-weight:600;font-size:18px;display:block;margin:12px 0}
.card h3{font-size:26px;font-weight:600}.card p{font-size:21px;color:#666;margin-top:16px;line-height:1.35}.ordem{background:#fdecec;border-color:#fdecec}.ordem p{color:#1a1a1a}
.passos{position:absolute;left:120px;top:200px;width:900px}.passo{display:flex;gap:30px;background:#fff;border:1px solid #d9d9d4;border-radius:16px;padding:24px 28px;height:170px;margin-bottom:20px}
.passo>b{font-size:40px;color:#dc3c3d}.passo i{font-style:normal;font-weight:600;color:#666;font-size:20px}.passo p{font-size:22px;margin-top:8px;line-height:1.35}
.funil{position:absolute;left:1080px;top:200px;width:720px}.funil img{width:720px;border:1px solid #d9d9d4;background:#fff;margin-bottom:24px}`;

(async () => {
  fs.mkdirSync(path.join(SAIDA, "slides"), { recursive: true });
  fs.mkdirSync(path.join(SAIDA, "diagramas"), { recursive: true });
  const html = `<!doctype html><html lang="pt-BR"><meta charset="utf-8"><style>${CSS}</style><body>${slides.join("")}</body></html>`;
  const arq = path.join(SAIDA, "slides", "deck.html");
  fs.writeFileSync(arq, html);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await p.goto("file://" + arq, { waitUntil: "networkidle" });
  const nomes = ["veredito", "pilares", "portoes", "bloqueios", "previsao", "carga_custo_ia", "unit_economics",
    "roadmap", "escala", "gargalos", "riscos", "proximas_72h"];
  const secs = await p.$$("section.s");
  for (let i = 0; i < secs.length; i++)
    await secs[i].screenshot({ path: path.join(SAIDA, "slides", `${String(i + 1).padStart(2, "0")}_${nomes[i]}.png`) });
  await p.pdf({ path: path.join(SAIDA, "slides", "Alfred_IA_Avaliacao_comercial.pdf"), width: "1920px", height: "1080px", printBackground: true });
  fs.unlinkSync(arq);
  // diagramas
  if (MERMAID) {
    const d = await b.newPage({ viewport: { width: 2400, height: 1400 }, deviceScaleFactor: 2 });
    await d.setContent(`<html><body style="margin:0;background:#fff"><div id="c"></div></body></html>`);
    await d.addScriptTag({ path: MERMAID });
    for (const f of fs.readdirSync(DIAG).filter((x) => x.endsWith(".mmd")).sort()) {
      const src = fs.readFileSync(path.join(DIAG, f), "utf8");
      const svg = await d.evaluate(async (s) => {
        mermaid.initialize({ startOnLoad: false, theme: "neutral", flowchart: { htmlLabels: false } });
        const { svg } = await mermaid.render("m" + Math.random().toString(36).slice(2), s);
        document.getElementById("c").innerHTML = svg; return svg;
      }, src);
      const base = f.replace(".mmd", "");
      fs.writeFileSync(path.join(SAIDA, "diagramas", base + ".svg"), svg);
      await (await d.$("#c svg")).screenshot({ path: path.join(SAIDA, "diagramas", base + ".png") });
    }
  }
  await b.close();
  console.log("ok", secs.length, "slides");
})();
