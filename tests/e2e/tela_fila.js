// Item 6 na tela (navegador de verdade, Playwright): planilhas acima de 3,5 MB
// vão direto ao Storage pela fila de análises; o chat recebe só o contexto.
// API e Storage simulados por interceptação. Uso:
//   node tests/e2e/tela_fila.js <contexto.json> <tamanho_bytes> <concluida|erro>
// Imprime um JSON com o que a página pediu.
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const [arquivoContexto, tamanhoTexto, statusFinal = 'concluida'] = process.argv.slice(2);
const contexto = JSON.parse(fs.readFileSync(arquivoContexto, 'utf8'));
const tamanho = Number(tamanhoTexto);
const ORIGEM = 'http://alfred.test';
const STORAGE = 'http://storage.test';
const PUBLICO = path.resolve(__dirname, '..', '..', 'public');
const TIPOS = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css' };

(async () => {
  const registro = { jobs: [], puts: [], chat: [], consultas: 0, erro: null };
  const navegador = await chromium.launch();
  try {
    const pagina = await navegador.newPage();
    await pagina.route('**/*', async (route) => {
      const pedido = route.request();
      const url = pedido.url();
      const caminho = url.split('?')[0].replace(ORIGEM, '');
      const json = (corpo) => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(corpo) });
      if (url.startsWith(STORAGE)) {
        registro.puts.push({ metodo: pedido.method(), bytes: (pedido.postDataBuffer() || Buffer.alloc(0)).length });
        return json({});
      }
      if (caminho === '/api/config') return json({ auth: false });
      if (caminho === '/api/analises/jobs' && pedido.method() === 'POST') {
        const nomes = JSON.parse(pedido.postData()).arquivos;
        registro.jobs.push(nomes);
        return json({
          job_id: 'j-1',
          uploads: nomes.map((n, i) => ({ nome: n, url: `${STORAGE}/up/${i}?token=t`, caminho: `x/${i}` })),
          max_bytes: 20 * 1024 * 1024,
        });
      }
      if (caminho === '/api/analises/jobs/j-1/iniciar') return json({ job_id: 'j-1', status: 'pendente' });
      if (caminho === '/api/analises/jobs/j-1') {
        registro.consultas += 1;
        if (registro.consultas < 2) return json({ id: 'j-1', status: 'processando' });
        if (statusFinal === 'erro') return json({ id: 'j-1', status: 'erro', erro: 'Planilha de estoque sem SKU.' });
        return json({ id: 'j-1', status: 'concluida', resultado: { analysis_context: contexto, avisos: [] } });
      }
      if (caminho === '/api/chat') {
        const corpo = (pedido.postDataBuffer() || Buffer.alloc(0)).toString('latin1');
        registro.chat.push({
          bytes: corpo.length,
          tem_arquivos: corpo.includes('name="files"'),
          tem_contexto: corpo.includes('name="analysis_context'),
        });
        return json({ reply: 'Lista de compras pronta.', documents: [], modo: 'mock' });
      }
      if (caminho.startsWith('/api/')) return json({});
      const relativo = ['', '/', '/app'].includes(caminho) ? 'index.html' : caminho.replace(/^\//, '');
      const arquivo = path.join(PUBLICO, relativo);
      if (arquivo.startsWith(PUBLICO) && fs.existsSync(arquivo) && fs.statSync(arquivo).isFile()) {
        return route.fulfill({ status: 200, contentType: TIPOS[path.extname(arquivo)] || 'application/octet-stream', body: fs.readFileSync(arquivo) });
      }
      return route.fulfill({ status: 404, body: '' });
    });
    await pagina.goto(`${ORIGEM}/app?intervalo_fila=200`);
    await pagina.waitForSelector('#fileInput', { state: 'attached' });
    await pagina.setInputFiles('#fileInput', [
      { name: 'vendas.csv', mimeType: 'text/csv', buffer: Buffer.alloc(tamanho, 'a') },
      { name: 'estoque.csv', mimeType: 'text/csv', buffer: Buffer.alloc(1000, 'b') },
      { name: 'fornecedores.csv', mimeType: 'text/csv', buffer: Buffer.alloc(1000, 'c') },
    ]);
    await pagina.click('#sendButton');
    if (statusFinal === 'erro') {
      await pagina.waitForSelector('.error', { timeout: 15000 });
      registro.erro = await pagina.innerText('.error');
    } else {
      await pagina.waitForFunction(
        () => [...document.querySelectorAll('.bubble')].some((b) => b.textContent.includes('Lista de compras pronta')),
        null,
        { timeout: 20000 },
      );
      registro.painel_tem_sku = await pagina.evaluate(() => document.body.innerText.length > 0);
    }
  } finally {
    await navegador.close();
  }
  process.stdout.write(JSON.stringify(registro));
})().catch((e) => {
  process.stderr.write(String(e && e.stack || e));
  process.exit(1);
});
