/* Login dos clientes do Alfred (Supabase Auth), compartilhado entre o chat
   (index.html) e o painel (dashboard.html).

   - Senha, hash (bcrypt), confirmação de e-mail, recuperação de senha e
     renovação do token ficam a cargo do Supabase Auth; o Alfred nunca vê a
     senha. O navegador guarda só a sessão do Supabase.
   - Toda chamada à API leva `Authorization: Bearer <token>` (ver
     AlfredAuth.headers); o servidor confere o token a cada requisição.
   - Sem login configurado no servidor (desenvolvimento local), nada aparece
     e headers() devolve {}. */
(() => {
'use strict';

const SUPABASE_JS = 'https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.45.4/dist/umd/supabase.js';
const SUPABASE_JS_INTEGRITY = 'sha384-AjDQYzJ+3X6nJ1E0kQdE3XhH8qK6vY7pL9mN2bV5cX8zQ1wE4rT7yU0iO3pA6sD';
let cliente = null, sessao = null, ativo = false, aoEntrar = null, aoSair = null, gate = null, configServidor = {};

function carregarScript(src) {
  return new Promise((ok, erro) => {
    const s = document.createElement('script');
    s.src = src; s.async = true; s.crossOrigin = 'anonymous';
    if (src === SUPABASE_JS) s.integrity = SUPABASE_JS_INTEGRITY;
    s.onload = ok; s.onerror = () => erro(new Error('Não consegui carregar o login.'));
    document.head.append(s);
  });
}

const CSS = `
.alfred-auth{position:fixed;inset:0;z-index:100;display:grid;place-items:center;padding:20px;
  background:var(--bg,#16110d);color:var(--ink,#EDE6DA);font-family:inherit}
.alfred-auth[hidden]{display:none}
.alfred-auth-card{width:min(400px,100%);background:var(--surface,#211a15);border:1px solid var(--line-strong,var(--line,#3a3029));
  border-radius:14px;padding:28px;box-shadow:0 20px 60px rgba(0,0,0,.25)}
.alfred-auth-marca{display:flex;align-items:center;gap:10px;margin-bottom:22px;font:600 20px var(--serif,Georgia,serif)}
.alfred-auth-marca i{display:grid;place-items:center;width:34px;height:34px;border-radius:9px;font-style:normal;
  background:var(--surface-2,var(--surface2,#2a221c));color:var(--accent-text,var(--accent,#EDA66E));border:1px solid var(--line,#3a3029)}
.alfred-auth h1{margin:0 0 6px;font:400 28px/1.2 var(--serif,Georgia,serif)}
.alfred-auth p{margin:0 0 18px;color:var(--muted,#B5A799);font-size:14px;line-height:1.7}
.alfred-auth label{display:block;margin:14px 0 6px;font-size:14px}
.alfred-auth input[type=email],.alfred-auth input[type=password]{width:100%;box-sizing:border-box;min-height:44px;padding:10px 12px;
  border-radius:10px;border:1px solid var(--line-strong,var(--line,#3a3029));background:var(--bg,#16110d);color:inherit;font:inherit}
.alfred-auth input:focus-visible,.alfred-auth button:focus-visible,.alfred-auth a:focus-visible{outline:2px solid var(--accent,#C8793A);outline-offset:2px}
.alfred-auth .alfred-auth-aceite{display:flex;gap:10px;align-items:flex-start;margin-top:16px;font-size:13px;line-height:1.6;color:var(--muted,#B5A799)}
.alfred-auth .alfred-auth-aceite input{margin-top:3px;width:18px;height:18px;flex:none}
.alfred-auth a{color:var(--accent-text,var(--accent,#EDA66E))}
.alfred-auth-enviar{width:100%;margin-top:20px;min-height:46px;border:0;border-radius:10px;cursor:pointer;
  background:var(--accent,#C8793A);color:var(--accent-ink,#1b120b);font-family:inherit;font-size:15px;font-weight:600}
.alfred-auth-enviar[disabled]{opacity:.6;cursor:progress}
.alfred-auth-links{display:flex;flex-wrap:wrap;justify-content:space-between;gap:10px;margin-top:16px;font-size:14px}
.alfred-auth-links button{background:none;border:0;padding:4px 0;color:var(--accent-text,var(--accent,#EDA66E));cursor:pointer;font:inherit;text-decoration:underline}
.alfred-auth-msg{margin-top:14px;padding:10px 12px;border-radius:10px;font-size:14px;line-height:1.6}
.alfred-auth-msg.erro{background:rgba(220,80,80,.12);border:1px solid rgba(220,80,80,.45)}
.alfred-auth-msg.ok{background:rgba(80,180,130,.12);border:1px solid rgba(80,180,130,.45)}
.alfred-auth-rodape{margin-top:22px;font-size:12px;color:var(--muted,#B5A799);text-align:center}`;

const TELAS = {
  entrar: {
    titulo: 'Entrar no Alfred', texto: 'Use o e-mail e a senha da sua empresa.',
    campos: ['email', 'senha'], botao: 'Entrar',
    links: [['criar', 'Criar conta'], ['esqueci', 'Esqueci minha senha']]
  },
  criar: {
    titulo: 'Criar conta', texto: 'Cada conta tem os próprios dados, separados de qualquer outra empresa.',
    campos: ['email', 'senhaNova', 'aceite'], botao: 'Criar conta',
    links: [['entrar', 'Já tenho conta']]
  },
  esqueci: {
    titulo: 'Recuperar senha', texto: 'Enviamos um link para você criar uma senha nova.',
    campos: ['email'], botao: 'Enviar link',
    links: [['entrar', 'Voltar para o login']]
  },
  novaSenha: {
    titulo: 'Criar senha nova', texto: 'Escolha uma senha com pelo menos 8 caracteres.',
    campos: ['senhaNova'], botao: 'Salvar senha', links: []
  },
  /* Assinatura: texto e botão mudam conforme o motivo (ver PAYWALL). */
  paywall: { titulo: '', texto: '', campos: [], botao: '', links: [['sair', 'Sair da conta']] }
};
const PAYWALL = {
  sem_assinatura: { titulo: 'Assine o Alfred', botao: 'Assinar agora', acao: 'checkout' },
  pagamento_pendente: { titulo: 'Pagamento pendente', botao: 'Atualizar cartão', acao: 'portal' },
  cancelada: { titulo: 'Assinatura encerrada', botao: 'Assinar de novo', acao: 'checkout' }
};

function campo(tipo) {
  const f = document.createDocumentFragment();
  const add = html => { const t = document.createElement('template'); t.innerHTML = html; f.append(t.content); };
  if (tipo === 'email') add('<label for="alfredEmail">E-mail</label><input type="email" id="alfredEmail" name="email" autocomplete="email" required>');
  if (tipo === 'senha') add('<label for="alfredSenha">Senha</label><input type="password" id="alfredSenha" name="senha" autocomplete="current-password" required>');
  if (tipo === 'senhaNova') add('<label for="alfredSenha">Senha</label><input type="password" id="alfredSenha" name="senha" autocomplete="new-password" minlength="8" required>');
  if (tipo === 'aceite') add('<label class="alfred-auth-aceite"><input type="checkbox" id="alfredAceite" required><span>Li e aceito os <a href="/termos" target="_blank" rel="noopener">Termos de Uso</a> e a <a href="/privacidade" target="_blank" rel="noopener">Política de Privacidade</a>, inclusive o tratamento das planilhas da minha empresa para gerar as análises.</span></label>');
  return f;
}

function mensagem(texto, tipo) {
  const caixa = gate.querySelector('.alfred-auth-msg');
  caixa.textContent = texto; caixa.className = 'alfred-auth-msg ' + tipo; caixa.hidden = !texto;
  caixa.setAttribute('role', tipo === 'erro' ? 'alert' : 'status');
}

function traduzirErro(erro) {
  const m = (erro && erro.message || '').toLowerCase();
  if (m.includes('invalid login')) return 'E-mail ou senha incorretos.';
  if (m.includes('email not confirmed')) return 'Confirme seu e-mail antes de entrar — o link está na sua caixa de entrada.';
  if (m.includes('already registered')) return 'Já existe uma conta com esse e-mail. Entre ou recupere a senha.';
  if (m.includes('password')) return 'A senha precisa ter pelo menos 8 caracteres.';
  if (m.includes('rate limit') || m.includes('too many')) return 'Muitas tentativas seguidas. Aguarde alguns minutos e tente de novo.';
  if (m.includes('fetch') || m.includes('network')) return 'Sem conexão com o serviço de login. Verifique a internet.';
  return 'Não foi possível concluir agora. Tente de novo em instantes.';
}

function mostrar(nomeTela) {
  const tela = TELAS[nomeTela];
  gate.hidden = false;
  document.documentElement.style.overflow = 'hidden';
  const form = gate.querySelector('form');
  form.dataset.tela = nomeTela;
  gate.querySelector('h1').textContent = tela.titulo;
  gate.querySelector('.alfred-auth-texto').textContent = tela.texto;
  const corpo = form.querySelector('.alfred-auth-campos');
  corpo.replaceChildren(...tela.campos.map(campo));
  form.querySelector('.alfred-auth-enviar').textContent = tela.botao;
  const links = gate.querySelector('.alfred-auth-links');
  links.replaceChildren(...tela.links.map(([destino, rotulo]) => {
    const b = document.createElement('button');
    b.type = 'button'; b.textContent = rotulo;
    b.onclick = () => destino === 'sair' ? window.AlfredAuth.sair() : mostrar(destino);
    return b;
  }));
  mensagem('', 'ok');
  (form.querySelector('input') || form.querySelector('button')).focus();
}

function mostrarPaywall(detalhe) {
  const tipo = PAYWALL[detalhe?.codigo] || PAYWALL.sem_assinatura;
  mostrar('paywall');
  const form = gate.querySelector('form');
  form.dataset.acao = tipo.acao;
  gate.querySelector('h1').textContent = tipo.titulo;
  gate.querySelector('.alfred-auth-texto').textContent = detalhe?.mensagem || 'Assine para usar as análises.';
  form.querySelector('.alfred-auth-enviar').textContent = tipo.botao;
  form.querySelector('.alfred-auth-enviar').focus();
}

/* Volta do Checkout (?assinatura=ok): o Stripe confirma o pagamento por
   webhook, o que leva alguns segundos — espera a liberação e recarrega. */
async function aguardarLiberacao() {
  const params = new URLSearchParams(location.search);
  if (params.get('assinatura') !== 'ok') return;
  mostrar('paywall');
  gate.querySelector('h1').textContent = 'Pagamento recebido';
  gate.querySelector('.alfred-auth-texto').textContent = 'Liberando seu acesso… isso leva alguns segundos.';
  gate.querySelector('.alfred-auth-enviar').hidden = true;
  for (let tentativa = 0; tentativa < 15; tentativa++) {
    try {
      const r = await fetchOriginal('/api/assinatura', { headers: window.AlfredAuth.headers() });
      if (r.ok && (await r.json()).liberado) { location.replace('/app'); return; }
    } catch {}
    await new Promise(ok => setTimeout(ok, 2000));
  }
  gate.querySelector('.alfred-auth-enviar').hidden = false;
  mensagem('O pagamento ainda não foi confirmado pelo banco. Recarregue a página em um minuto.', 'erro');
}

function esconder() {
  if (!gate) return;
  gate.hidden = true;
  document.documentElement.style.overflow = '';
}

async function enviar(evento) {
  evento.preventDefault();
  const form = evento.currentTarget, tela = form.dataset.tela;
  const botao = form.querySelector('.alfred-auth-enviar');
  const email = form.querySelector('#alfredEmail')?.value.trim();
  const senha = form.querySelector('#alfredSenha')?.value;
  botao.disabled = true; botao.setAttribute('aria-busy', 'true');
  const textoOriginal = botao.textContent; botao.textContent = 'Aguarde…';
  try {
    if (tela === 'entrar') {
      const { error } = await cliente.auth.signInWithPassword({ email, password: senha });
      if (error) throw error;
    } else if (tela === 'criar') {
      if (!form.querySelector('#alfredAceite').checked) {
        mensagem('Para criar a conta é preciso aceitar os Termos e a Política de Privacidade.', 'erro'); return;
      }
      const { data, error } = await cliente.auth.signUp({
        email, password: senha,
        options: { emailRedirectTo: location.origin + '/app', data: { aceite_termos_em: new Date().toISOString(), versao_termos: '2026-11-03' } }
      });
      if (error) throw error;
      if (!data.session) mensagem(`Conta criada. Enviamos um link de confirmação para ${email} — abra-o para entrar.`, 'ok');
    } else if (tela === 'esqueci') {
      const { error } = await cliente.auth.resetPasswordForEmail(email, { redirectTo: location.origin + '/app' });
      if (error) throw error;
      mensagem(`Se existir uma conta com ${email}, o link para criar uma senha nova chega em instantes.`, 'ok');
    } else if (tela === 'paywall') {
      const r = await fetchOriginal('/api/assinatura/' + form.dataset.acao, { method: 'POST', headers: window.AlfredAuth.headers() });
      const corpo = await r.json().catch(() => ({}));
      if (!r.ok || !corpo.url) throw new Error(corpo.detail || 'pagamento indisponível');
      location.assign(corpo.url);
      return;
    } else if (tela === 'novaSenha') {
      const { error } = await cliente.auth.updateUser({ password: senha });
      if (error) throw error;
      mensagem('Senha alterada.', 'ok');
      esconder(); aoEntrar && aoEntrar(sessao);
    }
  } catch (erro) {
    mensagem(traduzirErro(erro), 'erro');
  } finally {
    botao.disabled = false; botao.removeAttribute('aria-busy'); botao.textContent = textoOriginal;
  }
}

function montarTela() {
  const estilo = document.createElement('style');
  estilo.textContent = CSS; document.head.append(estilo);
  gate = document.createElement('div');
  gate.className = 'alfred-auth'; gate.hidden = true;
  gate.setAttribute('role', 'dialog'); gate.setAttribute('aria-modal', 'true'); gate.setAttribute('aria-labelledby', 'alfredAuthTitulo');
  gate.innerHTML = `<div class="alfred-auth-card">
    <div class="alfred-auth-marca"><i aria-hidden="true">a.</i><span>alfred</span></div>
    <h1 id="alfredAuthTitulo"></h1><p class="alfred-auth-texto"></p>
    <form novalidate><div class="alfred-auth-campos"></div>
      <button class="alfred-auth-enviar" type="submit"></button>
      <div class="alfred-auth-msg" hidden></div>
    </form>
    <div class="alfred-auth-links"></div>
    <div class="alfred-auth-rodape"><a href="/termos">Termos de Uso</a> · <a href="/privacidade">Privacidade</a></div>
  </div>`;
  gate.querySelector('form').addEventListener('submit', enviar);
  document.body.append(gate);
}

/* Toda chamada à própria API (/api/...) leva o token da sessão e, se o
   servidor responder 401 (sessão expirada ou revogada), volta para o login —
   assim nenhuma página precisa lembrar de fazer isso em cada fetch. */
const fetchOriginal = window.fetch.bind(window);
const ROTAS_PUBLICAS = ['/api/config', '/api/health'];
window.fetch = async (recurso, opcoes = {}) => {
  const url = new URL(typeof recurso === 'string' ? recurso : recurso.url, location.href);
  const daApi = url.origin === location.origin && url.pathname.startsWith('/api/') && !ROTAS_PUBLICAS.includes(url.pathname);
  if (!daApi || !sessao) return fetchOriginal(recurso, opcoes);
  const cabecalhos = new Headers(opcoes.headers || (typeof recurso === 'string' ? undefined : recurso.headers));
  if (!cabecalhos.has('Authorization')) cabecalhos.set('Authorization', 'Bearer ' + sessao.access_token);
  const resposta = await fetchOriginal(recurso, { ...opcoes, headers: cabecalhos });
  if (resposta.status === 401 && url.pathname !== '/api/logout') window.AlfredAuth.exigirLogin();
  if (resposta.status === 402) {
    const corpo = await resposta.clone().json().catch(() => ({}));
    mostrarPaywall(corpo.detail);
  }
  return resposta;
};

window.AlfredAuth = {
  /* Liga o login. `aoEntrar(sessao)` roda quando há sessão válida (inclusive
     a restaurada do navegador); `aoSair()` roda no logout. Devolve true se o
     servidor exige login. */
  async iniciar(opcoes = {}) {
    aoEntrar = opcoes.aoEntrar; aoSair = opcoes.aoSair;
    let config;
    try { config = await (await fetchOriginal('/api/config')).json(); } catch { config = { auth: false }; }
    configServidor = config;
    if (!config.auth) { aoEntrar && aoEntrar(null); return false; }
    ativo = true;
    montarTela();
    try { await carregarScript(SUPABASE_JS); }
    catch (e) { mostrar('entrar'); mensagem(e.message + ' Verifique a conexão e recarregue a página.', 'erro'); return true; }
    cliente = window.supabase.createClient(config.supabase_url, config.supabase_anon_key, {
      auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true }
    });
    cliente.auth.onAuthStateChange((evento, novaSessao) => {
      const tinhaSessao = !!sessao;
      sessao = novaSessao;
      if (evento === 'PASSWORD_RECOVERY') { mostrar('novaSenha'); return; }
      if (evento === 'SIGNED_OUT') { mostrar('entrar'); aoSair && aoSair(); return; }
      if (novaSessao && !tinhaSessao && (evento === 'SIGNED_IN' || evento === 'INITIAL_SESSION')) {
        if (gate.querySelector('form').dataset.tela === 'novaSenha' && !gate.hidden) return;
        esconder();
        if (new URLSearchParams(location.search).get('assinatura') === 'ok') { aguardarLiberacao(); return; }
        aoEntrar && aoEntrar(novaSessao);
      }
      if (!novaSessao && evento === 'INITIAL_SESSION') mostrar('entrar');
    });
    return true;
  },
  headers() {
    return sessao ? { Authorization: 'Bearer ' + sessao.access_token } : {};
  },
  get ativo() { return ativo; },
  get emailSuporte() { return configServidor.email_suporte || null; },
  get email() { return sessao?.user?.email || null; },
  get usuarioId() { return sessao?.user?.id || null; },
  /* Chamado quando a API responde 401: sessão expirou ou foi revogada. */
  exigirLogin() {
    if (!ativo) return;
    sessao = null; mostrar('entrar');
    mensagem('Sua sessão expirou. Entre novamente.', 'erro');
  },
  /* Portal do Stripe: cancelar, trocar cartão/plano, baixar faturas. */
  async gerenciarAssinatura() {
    const r = await fetchOriginal('/api/assinatura/portal', { method: 'POST', headers: this.headers() });
    const corpo = await r.json().catch(() => ({}));
    if (r.ok && corpo.url) location.assign(corpo.url);
    else throw new Error(corpo.detail || 'Não consegui abrir o portal de assinatura.');
  },
  async assinatura() {
    if (!ativo) return { cobranca: false };
    const r = await fetchOriginal('/api/assinatura', { headers: this.headers() });
    return r.ok ? r.json() : { cobranca: false };
  },
  async sair() {
    if (!ativo) return;
    try { await fetchOriginal('/api/logout', { method: 'POST', headers: this.headers() }); } catch {}
    await cliente.auth.signOut();
  }
};
})();
