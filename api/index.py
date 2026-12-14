"""
API serverless (Vercel) que expõe o pipeline de compras via um chat.

Endpoints:
  GET  /              -> serve a página de chat (public/index.html)
  GET  /dashboard      -> serve o dashboard do banco de dados (public/dashboard.html)
  GET  /api/health     -> healthcheck simples
  POST /api/chat       -> mensagem de chat, com ou sem as 3 planilhas anexadas
  POST /api/backtest    -> estima R$ evitado em ruptura/excesso (src/backtest.py)
  POST /api/backtest-comparativo -> compara baseline (média móvel) x previsão nova em janela deslizante
  POST /api/exportar    -> exporta um documento/plano de compras em PDF, XLSX ou CSV
  GET  /api/report      -> (compatibilidade) gera o relatório único de src/main.py
  GET  /api/historico[/{periodo}] -> consulta o histórico persistente de pedidos
  GET  /api/dashboard   -> métricas agregadas (histórico de pedidos + uso do chat) para o dashboard
  POST /api/decisoes    -> registra a decisão do comprador sobre sugestões do Alfred
  POST /api/decisoes/resultado -> fecha o ciclo (vendeu/rompeu/sobrou) das decisões já registradas
  GET  /api/decisoes/painel    -> painel de aprendizado (taxa de aceitação, erro de previsão realizado)

Este arquivo só monta o app: as rotas ficam em src/rotas/ (uma por
assunto: páginas, conta, voz, chat, análises, histórico) e nenhum cálculo
numérico vive nelas — só orquestram os módulos de /src (ingest, analysis,
ai_report). O sistema continua apenas recomendando
compras — nada aqui executa uma compra de verdade.

Segurança:
  - A ANTHROPIC_API_KEY só é lida de variável de ambiente no servidor; nunca
    é enviada, logada ou exposta ao navegador.
  - Uploads são validados por extensão, tamanho e quantidade antes de
    tocarem em pandas; nada é gravado em disco (tudo em memória).
  - Toda rota de dados exige login (Supabase Auth, ver src/auth.py) e só
    enxerga os dados da empresa do usuário (tenant_id). Em produção o app
    se recusa a subir sem as chaves do Supabase configuradas.
  - Erros inesperados nunca retornam o traceback ao cliente.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.gzip import GZipMiddleware

ROOT_DIR = Path(__file__).resolve().parent.parent
PUBLIC_DIR = ROOT_DIR / "public"
sys.path.insert(0, str(ROOT_DIR / "src"))

from conta import VARIAVEIS_EMPRESA  # noqa: E402
from protecao import instalar as instalar_protecao  # noqa: E402
from registro import registrar  # noqa: E402
from rotas import analises, cadastros, chat, conta, fila, historico, modos, paginas, voz  # noqa: E402


def _validar_configuracao_producao() -> None:
    """Sem login configurado, o Alfred só sobe no modo local ligado de
    propósito (ALFRED_MODO_LOCAL=1), em qualquer hospedagem.

    Em produção (VERCEL_ENV=production, variável que o próprio Vercel
    injeta automaticamente) o Alfred só sobe com login de verdade
    configurado (Supabase Auth, ver src/auth.py) e com o banco onde cada
    empresa tem os próprios dados. Sem isso, levanta RuntimeError para o
    cold start da function falhar (toda requisição vira 500) até as
    variáveis serem configuradas — nunca um sistema aberto em produção.

    Fora de produção, a falta de cobrança ou dos dados da empresa só gera um
    aviso (o recurso correspondente fica desligado).
    """
    em_producao = os.environ.get("VERCEL_ENV") == "production"
    login_configurado = bool(os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_ANON_KEY"))
    pediu_modo_local = os.environ.get("ALFRED_MODO_LOCAL") == "1"
    if em_producao and pediu_modo_local:
        raise RuntimeError("ALFRED_MODO_LOCAL=1 é proibido em produção: o modo local não tem login.")
    # Em produção, a checagem completa logo abaixo já recusa (com a lista inteira).
    if not login_configurado and not pediu_modo_local and not em_producao:
        raise RuntimeError(
            "Login não configurado (faltam SUPABASE_URL e/ou SUPABASE_ANON_KEY) — recusando subir aberto. "
            "Configure o login, ou, só no seu próprio computador, ligue o modo local com ALFRED_MODO_LOCAL=1."
        )
    if not login_configurado:
        registrar(
            "aviso",
            "modo_local",
            efeito="sem login: só pedidos vindos deste mesmo computador são atendidos",
        )
    faltando = [
        nome
        for nome in (
            "SUPABASE_URL",
            "SUPABASE_ANON_KEY",
            "SUPABASE_SERVICE_ROLE_KEY",
            "STRIPE_SECRET_KEY",
            "STRIPE_PRICE_ID",
            "STRIPE_WEBHOOK_SECRET",
            # Dados da empresa nos Termos e na Política de Privacidade (LGPD).
            *VARIAVEIS_EMPRESA.values(),
        )
        if not os.environ.get(nome)
    ]
    if not faltando:
        return
    if em_producao:
        raise RuntimeError(
            f"Variáveis ausentes em produção: {', '.join(faltando)} — recusando subir "
            "sem login de clientes (Supabase Auth), banco por empresa e cobrança (Stripe). Configure-as "
            "no projeto Vercel (Settings → Environment Variables) antes de fazer deploy."
        )
    registrar(
        "aviso",
        "configuracao_incompleta",
        faltando=faltando,
        efeito="neste ambiente o que depende delas fica desligado (login, cobrança e/ou páginas legais)",
    )


_validar_configuracao_producao()

app = FastAPI(title="Alfred - API")
instalar_protecao(app, PUBLIC_DIR)
# A análise (analysis_context) tem ~3,8 KB por SKU em JSON e comprime ~11x:
# com gzip, a resposta de uma loja de 1.000+ SKUs fica longe do limite de
# 4,5 MB por resposta da Vercel. SSE (text/event-stream) fica de fora.
app.add_middleware(GZipMiddleware, minimum_size=1024)

for _modulo in (paginas, conta, voz, chat, analises, fila, historico, modos, cadastros):
    app.include_router(_modulo.router)
