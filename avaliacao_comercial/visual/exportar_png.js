// PNG (2x) de cada SVG em graficos/, pelo Chromium já instalado (sem instalar nada).
// Uso: node avaliacao_comercial/visual/exportar_png.js
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");
(async () => {
  const pasta = path.join(__dirname, "graficos");
  const browser = await chromium.launch();
  const page = await browser.newPage({ deviceScaleFactor: 2 });
  for (const f of fs.readdirSync(pasta).filter((n) => n.endsWith(".svg")).sort()) {
    const svg = fs.readFileSync(path.join(pasta, f), "utf8");
    const w = +svg.match(/width="(\d+)"/)[1], h = +svg.match(/height="(\d+)"/)[1];
    await page.setViewportSize({ width: w, height: h });
    await page.setContent(`<!doctype html><meta charset="utf-8"><style>body{margin:0}</style>${svg}`);
    await page.locator("svg").first().screenshot({ path: path.join(pasta, f.replace(".svg", ".png")) });
    console.log("ok", f);
  }
  await browser.close();
})();
