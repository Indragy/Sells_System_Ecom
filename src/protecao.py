"""
Proteções aplicadas a TODA requisição do Alfred (ver `instalar` em
api/index.py):

1. Código de atendimento (`X-Request-Id`) em cada resposta, também gravado
   no registro — o cliente informa o código ao suporte e o erro é achado.
2. Erro inesperado nunca chega cru ao cliente: vira uma página (navegador)
   ou um JSON (API) com mensagem clara e o código de atendimento; o detalhe
   técnico vai só para o registro.
3. Páginas 404 e 500 com o visual do Alfred.
4. Cabeçalhos de segurança (HSTS, CSP, anti-clickjacking, nosniff etc.).
5. Limite de requisições por IP, mais apertado nas rotas caras (IA) e nas
   tentativas com sessão inválida (força bruta de token).

Onde a contagem fica: com UPSTASH_REDIS_REST_URL e UPSTASH_REDIS_REST_TOKEN
definidas, num Redis (Upstash, pela API REST — sem pacote extra), e vale
para TODAS as instâncias do servidor (janela fixa por minuto). Sem elas, ou
se o Redis não responder, na memória de cada instância (proteção contra
abuso, não uma cota exata). O login em si (senha) é limitado pelo próprio
Supabase Auth.
"""

from __future__ import annotations

import html
import json
import os
import time
import urllib.request
import uuid
from collections import defaultdict, deque
from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from registro import registrar

# (prefixo da rota, máximo de requisições, janela em segundos) — o primeiro
# prefixo que casar vale. Webhook do Stripe fica de fora: quem chama é o Stripe.
LIMITES = [
    ("/api/stripe/webhook", None, None),
    ("/api/chat", 30, 60),
    ("/api/backtest", 10, 60),
    ("/api/analises/jobs", 30, 60),
    ("/api/conta", 10, 60),
    ("/api/assinatura", 20, 60),
    ("/api/exportar", 30, 60),
    ("/api/", 120, 60),
]
# Respostas 401 seguidas do mesmo IP (token inventado/expirado em série).
LIMITE_FALHAS_LOGIN = (20, 300)

_janelas: dict[tuple[str, str], deque] = defaultdict(deque)
_falhas: dict[str, deque] = defaultdict(deque)

_TEXTOS = {
    404: ("Página não encontrada", "O endereço que você abriu não existe ou mudou de lugar."),
    429: ("Muitas tentativas", "Você fez muitas requisições em pouco tempo. Aguarde um minuto e tente de novo."),
    500: ("Algo deu errado do nosso lado", "Já registramos o problema. Tente de novo em instantes."),
}


def _ip(request: Request) -> str:
    """IP do cliente para o limite de requisições. Só confia em cabeçalho de
    proxy quando o Alfred está atrás de um proxy que o escreve (o cliente
    não consegue falsificar): Vercel (x-real-ip) ou Cloudflare
    (cf-connecting-ip). Fora disso, o endereço da conexão — um
    X-Forwarded-For inventado não muda nada (auditoria independente de
    10/11/2026)."""
    proxy = os.environ.get("ALFRED_PROXY_CONFIAVEL") or ("vercel" if os.environ.get("VERCEL") else "nenhum")
    if proxy == "vercel":
        real = request.headers.get("x-real-ip") or request.headers.get("x-vercel-forwarded-for")
        if real:
            return real.split(",")[0].strip()
    elif proxy == "cloudflare":
        real = request.headers.get("cf-connecting-ip")
        if real:
            return real.strip()
    return request.client.host if request.client else "desconhecido"


def _estourou(fila: deque, maximo: int, janela: int, agora: float) -> bool:
    while fila and fila[0] <= agora - janela:
        fila.popleft()
    if len(fila) >= maximo:
        return True
    fila.append(agora)
    return False


_TIMEOUT_REDIS_SEGUNDOS = 1.5


def _enviar_upstash(url: str, token: str, comandos: list[list]) -> list[dict]:
    """Executa comandos no Redis do Upstash numa só ida (endpoint /pipeline)."""
    pedido = urllib.request.Request(  # noqa: S310 — URL vem da configuração do servidor (https), nunca do usuário
        url.rstrip("/") + "/pipeline",
        data=json.dumps(comandos).encode("utf-8"),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(pedido, timeout=_TIMEOUT_REDIS_SEGUNDOS) as resposta:  # noqa: S310 — URL vem da configuração
        return json.loads(resposta.read().decode("utf-8"))


def _redis_configurado() -> tuple[str, str] | None:
    url = os.environ.get("UPSTASH_REDIS_REST_URL")
    token = os.environ.get("UPSTASH_REDIS_REST_TOKEN")
    return (url, token) if url and token else None


def _contar_no_redis(chave: str, janela: int) -> int:
    url, token = _redis_configurado()
    resultado = _enviar_upstash(url, token, [["INCR", chave], ["EXPIRE", chave, int(janela)]])
    return int(resultado[0]["result"])


def _ler_do_redis(chave: str) -> int:
    url, token = _redis_configurado()
    valor = _enviar_upstash(url, token, [["GET", chave]])[0].get("result")
    return int(valor) if valor is not None else 0


def _janela_fixa(janela: int) -> int:
    return int(time.time() // janela)


_ENDERECOS_DO_PROPRIO_COMPUTADOR = {"127.0.0.1", "::1", "localhost", "testclient"}


def _pedido_de_fora_no_modo_local(request: Request) -> bool:
    """No modo local não há login: qualquer pedido que não venha do próprio
    computador (outra máquina da rede, ou passando por proxy) é recusado."""
    from auth import auth_configurada, modo_local_ativo

    if auth_configurada() or not modo_local_ativo():
        return False
    host = request.client.host if request.client else ""
    return host not in _ENDERECOS_DO_PROPRIO_COMPUTADOR or bool(request.headers.get("x-forwarded-for"))


def _limite_da_rota(caminho: str):
    for prefixo, maximo, janela in LIMITES:
        if caminho.startswith(prefixo):
            return prefixo, maximo, janela
    return None, None, None


def _csp() -> str:
    conexoes = ["'self'"]
    url_supabase = os.environ.get("SUPABASE_URL")
    if url_supabase:
        partes = urlparse(url_supabase)
        conexoes.append(f"{partes.scheme}://{partes.netloc}")
    return "; ".join(
        [
            "default-src 'self'",
            # As telas usam scripts e estilos embutidos na própria página.
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net",
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
            "font-src 'self' https://fonts.gstatic.com",
            "img-src 'self' data: blob:",
            f"connect-src {' '.join(conexoes)}",
            "frame-ancestors 'none'",
            "base-uri 'self'",
            "form-action 'self'",
            "object-src 'none'",
        ]
    )


def cabecalhos_seguranca() -> dict[str, str]:
    return {
        "Strict-Transport-Security": "max-age=63072000; includeSubDomains",
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
        "Content-Security-Policy": _csp(),
    }


def _quer_html(request: Request) -> bool:
    return not request.url.path.startswith("/api/") and "text/html" in request.headers.get("accept", "")


def resposta_de_erro(request: Request, codigo: int, id_requisicao: str, pasta_publica: Path) -> Response:
    titulo, mensagem = _TEXTOS.get(codigo, _TEXTOS[500])
    if _quer_html(request):
        pagina = (pasta_publica / "erro.html").read_text(encoding="utf-8")
        for marcador, valor in {
            "CODIGO": str(codigo),
            "TITULO": titulo,
            "MENSAGEM": mensagem,
            "REFERENCIA": f"Código de atendimento: {id_requisicao}",
        }.items():
            pagina = pagina.replace("{{" + marcador + "}}", html.escape(valor))
        return HTMLResponse(pagina, status_code=codigo)
    return JSONResponse({"detail": f"{titulo}. {mensagem}", "codigo_atendimento": id_requisicao}, status_code=codigo)


def instalar(app: FastAPI, pasta_publica: Path) -> None:
    @app.middleware("http")
    async def _protecao(request: Request, call_next):
        id_requisicao = uuid.uuid4().hex[:12]
        request.state.id_requisicao = id_requisicao
        caminho = request.url.path
        ip = _ip(request)
        agora = time.monotonic()

        if _pedido_de_fora_no_modo_local(request):
            registrar("aviso", "modo_local_pedido_externo_recusado", requisicao=id_requisicao, rota=caminho, ip=ip)
            resposta = JSONResponse(
                {"detail": "Este Alfred está no modo local (sem login) e só atende o próprio computador."},
                status_code=403,
            )
            resposta.headers["X-Request-Id"] = id_requisicao
            return resposta

        prefixo, maximo, janela = _limite_da_rota(caminho)
        maximo_falhas, janela_falhas = LIMITE_FALHAS_LOGIN
        chave_falhas = f"alfred:falhas:{ip}:{_janela_fixa(janela_falhas)}"
        usar_redis = _redis_configurado() is not None
        bloqueado = False
        if usar_redis:
            try:
                if maximo is not None:
                    chave = f"alfred:limite:{prefixo}:{ip}:{_janela_fixa(janela)}"
                    bloqueado = _contar_no_redis(chave, janela) > maximo
                if caminho.startswith("/api/") and _ler_do_redis(chave_falhas) >= maximo_falhas:
                    bloqueado = True
            except Exception as exc:  # noqa: BLE001 — Redis fora do ar nunca derruba o Alfred
                registrar("aviso", "limite_redis_indisponivel", excecao=exc, requisicao=id_requisicao)
                usar_redis = False
                bloqueado = False
        fila_falhas = _falhas[ip]
        if not usar_redis:
            if maximo is not None and _estourou(_janelas[(ip, prefixo)], maximo, janela, agora):
                bloqueado = True
            while fila_falhas and fila_falhas[0] <= agora - janela_falhas:
                fila_falhas.popleft()
            if caminho.startswith("/api/") and len(fila_falhas) >= maximo_falhas:
                bloqueado = True

        if bloqueado:
            registrar("aviso", "limite_excedido", requisicao=id_requisicao, rota=caminho, ip=ip)
            resposta = resposta_de_erro(request, 429, id_requisicao, pasta_publica)
            resposta.headers["Retry-After"] = "60"
        else:
            try:
                resposta = await call_next(request)
            except Exception as exc:  # noqa: BLE001 — falha aqui é registrada e nunca derruba o fluxo principal
                registrar("erro", "erro_inesperado", excecao=exc, requisicao=id_requisicao, rota=caminho)
                resposta = resposta_de_erro(request, 500, id_requisicao, pasta_publica)
            if resposta.status_code == 401:
                if usar_redis:
                    try:
                        _contar_no_redis(chave_falhas, janela_falhas)
                    except Exception as exc:  # noqa: BLE001 — falha aqui é registrada e nunca derruba o fluxo principal
                        registrar("aviso", "limite_redis_indisponivel", excecao=exc, requisicao=id_requisicao)
                        fila_falhas.append(agora)
                else:
                    fila_falhas.append(agora)

        for nome, valor in cabecalhos_seguranca().items():
            resposta.headers.setdefault(nome, valor)
        resposta.headers["X-Request-Id"] = id_requisicao
        return resposta

    @app.exception_handler(StarletteHTTPException)
    async def _http_erro(request: Request, exc: StarletteHTTPException):
        id_requisicao = getattr(request.state, "id_requisicao", uuid.uuid4().hex[:12])
        if exc.status_code == 404:
            return resposta_de_erro(request, 404, id_requisicao, pasta_publica)
        # Demais erros HTTP (400, 401, 402...) mantêm a mensagem escrita para o cliente.
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code, headers=getattr(exc, "headers", None))


def limpar_limites() -> None:
    """Só para testes."""
    _janelas.clear()
    _falhas.clear()
