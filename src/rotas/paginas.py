"""Páginas e arquivos públicos (início, ajuda, termos, ícones, robots, sitemap) e /api/health."""

from __future__ import annotations

import html

from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response

from auth import (
    config_publica,
    esquecer_token,
)
from conta import (
    renderizar_pagina_legal,
)
from registro import registrar
from rotas.comum import (
    PUBLIC_DIR,
    _url_publica,
)

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
def inicio(request: Request) -> HTMLResponse:
    # Toda requisição (página e API) passa por esta função no Vercel; a
    # própria FastAPI decide, pelo path, se serve a página ou os endpoints
    # abaixo. Isso evita misturar builds de função Python com build estático
    # no mesmo vercel.json (combinação não suportada pelo Vercel).
    # "/" é a página de apresentação; o app em si fica em /app.
    pagina = (PUBLIC_DIR / "inicio.html").read_text(encoding="utf-8")
    return HTMLResponse(pagina.replace("{{URL_PUBLICA}}", html.escape(_url_publica(request))))


@router.get("/app")
def home() -> FileResponse:
    return FileResponse(PUBLIC_DIR / "index.html")


@router.get("/ajuda", response_class=HTMLResponse)
def ajuda() -> HTMLResponse:
    return HTMLResponse(renderizar_pagina_legal("ajuda", PUBLIC_DIR))


_MODELOS = {"vendas.csv", "estoque.csv", "fornecedores.csv"}


@router.get("/modelos/{nome}")
def modelo_planilha(nome: str) -> FileResponse:
    if nome not in _MODELOS:  # lista fechada: nunca serve outro arquivo do disco
        raise HTTPException(status_code=404)
    return FileResponse(
        PUBLIC_DIR / "modelos" / nome,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="modelo-{nome}"'},
    )


@router.get("/og.png")
def imagem_compartilhamento() -> FileResponse:
    return FileResponse(PUBLIC_DIR / "og.png", media_type="image/png")


@router.get("/robots.txt", response_class=Response)
def robots(request: Request) -> Response:
    base = _url_publica(request)
    conteudo = (
        f"User-agent: *\nAllow: /\nDisallow: /api/\nDisallow: /app\nDisallow: /dashboard\nSitemap: {base}/sitemap.xml\n"
    )
    return Response(conteudo, media_type="text/plain")


@router.get("/sitemap.xml", response_class=Response)
def sitemap(request: Request) -> Response:
    base = html.escape(_url_publica(request))
    urls = "".join(f"<url><loc>{base}{caminho}</loc></url>" for caminho in ("/", "/ajuda", "/termos", "/privacidade"))
    conteudo = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>'
    return Response(conteudo, media_type="application/xml")


@router.get("/dashboard")
def dashboard_page() -> FileResponse:
    return FileResponse(PUBLIC_DIR / "dashboard.html")


@router.get("/ferramentas")
def ferramentas_page() -> FileResponse:
    """Ferramentas dos Modos do Alfred: cotação, lucro e projeção, mercado e parâmetros."""
    return FileResponse(PUBLIC_DIR / "ferramentas.html")


@router.get("/manifest.json")
def manifest() -> FileResponse:
    return FileResponse(PUBLIC_DIR / "manifest.json", media_type="application/manifest+json")


@router.get("/auth.js")
def auth_js() -> FileResponse:
    return FileResponse(PUBLIC_DIR / "auth.js", media_type="application/javascript")


@router.get("/alfred-ui.css")
def alfred_ui_css() -> FileResponse:
    """Acabamento e animações compartilhados pelas telas."""
    return FileResponse(PUBLIC_DIR / "alfred-ui.css", media_type="text/css")


@router.get("/alfred-ui.js")
def alfred_ui_js() -> FileResponse:
    return FileResponse(PUBLIC_DIR / "alfred-ui.js", media_type="application/javascript")


@router.get("/sw.js")
def service_worker() -> FileResponse:
    return FileResponse(PUBLIC_DIR / "sw.js", media_type="application/javascript")


@router.get("/icon-192.png")
def icon_192() -> FileResponse:
    return FileResponse(PUBLIC_DIR / "icon-192.png", media_type="image/png")


@router.get("/icon-512.png")
def icon_512() -> FileResponse:
    return FileResponse(PUBLIC_DIR / "icon-512.png", media_type="image/png")


@router.get("/icon-maskable-512.png")
def icon_maskable_512() -> FileResponse:
    return FileResponse(PUBLIC_DIR / "icon-maskable-512.png", media_type="image/png")


@router.get("/api/config")
def config() -> dict:
    """Configuração pública para o navegador: se há login e como falar com o
    Supabase Auth (URL + chave anon, que é pública por definição)."""
    return config_publica()


@router.post("/api/logout")
def logout(authorization: str | None = Header(default=None)) -> dict:
    """O logout de verdade (revogar a sessão) é feito pelo navegador no
    Supabase Auth; aqui só esquecemos o token do cache local de validação,
    para ele parar de valer neste servidor imediatamente."""
    esquecer_token(authorization)
    return {"ok": True}


@router.get("/termos", response_class=HTMLResponse)
def termos() -> HTMLResponse:
    return HTMLResponse(renderizar_pagina_legal("termos", PUBLIC_DIR))


@router.get("/privacidade", response_class=HTMLResponse)
def privacidade() -> HTMLResponse:
    return HTMLResponse(renderizar_pagina_legal("privacidade", PUBLIC_DIR))


@router.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


def _checar_banco() -> str:
    import assinatura

    client = assinatura._obter_client()
    if client is None:
        return "nao_configurado"
    client.table(assinatura.TABELA).select("tenant_id").limit(1).execute()
    return "ok"


def _checar_redis() -> str:
    from protecao import _enviar_upstash, _redis_configurado

    configurado = _redis_configurado()
    if not configurado:
        return "nao_configurado"
    resposta = _enviar_upstash(*configurado, [["PING"]])
    return "ok" if resposta and resposta[0].get("result") == "PONG" else "falhou"


@router.get("/api/health/completo")
def health_completo() -> JSONResponse:
    """Para o monitor externo (UptimeRobot etc.): confere banco e Redis de
    verdade. 503 se algum configurado falhar; nunca expõe endereço ou chave."""
    checagens: dict[str, str] = {}
    for nome, checar in (("banco", _checar_banco), ("redis", _checar_redis)):
        try:
            checagens[nome] = checar()
        except Exception as exc:  # noqa: BLE001 — o detalhe fica só no registro
            registrar("erro", f"health_{nome}_falhou", excecao=exc)
            checagens[nome] = "falhou"
    ok = "falhou" not in checagens.values()
    return JSONResponse({"status": "ok" if ok else "degradado", **checagens}, status_code=200 if ok else 503)
