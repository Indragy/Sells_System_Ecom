/* Movimento compartilhado das telas do Alfred. Cada página diz, no <body>,
   o que animar (seletores CSS), e isto vale também para o que for criado
   depois pelo JavaScript da página:
     data-ui-revelar  entram em sequência quando aparecem na tela
     data-ui-elevar   cartões que respondem ao cursor
     data-ui-brilho   botões principais com reflexo
     data-ui-contar   números que sobem até o valor ao aparecer
   Sem movimento quando a pessoa pediu "reduzir movimento" no sistema. */
(() => {
  'use strict';
  const corpo = document.body;
  if (!corpo) return;
  const reduzir = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const seletor = nome => (corpo.dataset[nome] || '').trim();
  const sel = { revelar: seletor('uiRevelar'), elevar: seletor('uiElevar'), brilho: seletor('uiBrilho'), contar: seletor('uiContar') };

  /* Números: "R$ 12.345,67" sobe de 0 até 12.345,67 mantendo prefixo, sufixo e casas. */
  const NUM = /-?\d{1,3}(?:\.\d{3})+(?:,\d+)?|-?\d+(?:,\d+)?/;
  function contar(el) {
    if (el.dataset.uiContado) return;
    el.dataset.uiContado = '1';
    const texto = el.textContent, m = texto.match(NUM);
    if (!m || reduzir) return;
    const casas = (m[0].split(',')[1] || '').length;
    const alvo = parseFloat(m[0].replace(/\./g, '').replace(',', '.'));
    if (!isFinite(alvo) || alvo === 0) return;
    const fmt = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas });
    const antes = texto.slice(0, m.index), depois = texto.slice(m.index + m[0].length);
    const inicio = performance.now(), duracao = 1100;
    (function passo(agora) {
      const t = Math.min((agora - inicio) / duracao, 1), e = 1 - Math.pow(1 - t, 3);
      el.textContent = antes + fmt.format(alvo * e) + depois;
      if (t < 1) requestAnimationFrame(passo); else el.textContent = texto;
    })(inicio);
  }

  const visto = new IntersectionObserver(entradas => {
    for (const e of entradas) {
      if (!e.isIntersecting) continue;
      e.target.classList.add('ui-revelado');
      visto.unobserve(e.target);
      if (sel.contar) {
        if (e.target.matches(sel.contar)) contar(e.target);
        e.target.querySelectorAll(sel.contar).forEach(contar);
      }
    }
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });

  function aplicar(raiz) {
    if (!(raiz instanceof Element)) return;
    const todos = s => s ? [...(raiz.matches(s) ? [raiz] : []), ...raiz.querySelectorAll(s)] : [];
    if (!reduzir) {
      const irmaos = new Map();
      for (const el of todos(sel.revelar)) {
        if (el.hasAttribute('data-ui-revelar-alvo')) continue;
        // Sequência entre irmãos: 70 ms entre um e outro, no máximo 6 passos.
        const pai = el.parentElement, n = irmaos.get(pai) || 0;
        irmaos.set(pai, n + 1);
        el.style.setProperty('--ui-atraso', Math.min(n, 6) * 70 + 'ms');
        el.setAttribute('data-ui-revelar-alvo', '');
        visto.observe(el);
      }
    }
    todos(sel.elevar).forEach(el => el.classList.add('ui-elevar'));
    todos(sel.brilho).forEach(el => el.classList.add('ui-brilho'));
    if (sel.contar) todos(sel.contar).forEach(el => { if (!el.closest('[data-ui-revelar-alvo]:not(.ui-revelado)')) visto.observe(el); });
  }

  /* Reflexo que segue o mouse dentro do cartão. */
  corpo.addEventListener('pointermove', ev => {
    const alvo = ev.target instanceof Element && ev.target.closest('.ui-elevar');
    if (!alvo) return;
    const r = alvo.getBoundingClientRect();
    alvo.style.setProperty('--ui-x', ev.clientX - r.left + 'px');
    alvo.style.setProperty('--ui-y', ev.clientY - r.top + 'px');
  }, { passive: true });

  aplicar(corpo);
  new MutationObserver(lista => lista.forEach(m => m.addedNodes.forEach(aplicar)))
    .observe(corpo, { childList: true, subtree: true });

  window.AlfredUI = { aplicar, contar };
})();
