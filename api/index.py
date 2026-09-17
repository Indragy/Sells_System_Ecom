"""
API serverless (Vercel) que expõe o pipeline de compras via um chat.

Endpoints:
  GET  /              -> serve a página de chat (public/index.html)
  GET  /api/health     -> healthcheck simples
  POST /api/chat       -> mensagem de chat, com ou sem as 3 planilhas anexadas
  GET  /api/report      -> (compatibilidade) gera o relatório único de src/main.py

Nenhum cálculo numérico vive aqui: este arquivo só orquestra os módulos de
/src (ingest, analysis, ai_report). O sistema continua apenas recomendando
compras — nada aqui executa uma compra de verdade.

Segurança:
  - A ANTHROPIC_API_KEY só é lida de variável de ambiente no servidor; nunca
    é enviada, logada ou exposta ao navegador.
  - Uploads são validados por extensão, tamanho e quantidade antes de
    tocarem em pandas; nada é gravado em disco (tudo em memória).
  - Se APP_ACCESS_CODE estiver definida, todo /api/chat e /api/report exige
    o header X-Access-Code correspondente — evita que a URL pública gaste
    créditos da API caso alguém a encontre. Sem essa variável, o acesso é
    aberto (conveniente em desenvolvimento).
  - Erros inesperados nunca retornam o traceback ao cliente.
"""
from __future__ import annotations

import io
import json
import os
import sys
from pathlib import Path
from typing import Optional

import pandas as pd
from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse

ROOT_DIR = Path(__file__).resolve().parent.parent
PUBLIC_DIR = ROOT_DIR / "public"
sys.path.insert(0, str(ROOT_DIR / "src"))

from ai_report import (  # noqa: E402
    gerar_analise_e_documentos,
    gerar_relatorio_markdown,
    montar_payload,
    responder_pergunta_chat,
)
from analysis import analisar_skus  # noqa: E402
from ingest import SchemaError, carregar_dados  # noqa: E402

app = FastAPI(title="Agente de Compras - API")

MAX_ARQUIVOS = 3
MAX_BYTES_POR_ARQUIVO = 2 * 1024 * 1024  # 2MB é bastante folga para estas planilhas


@app.get("/")
def home() -> FileResponse:
    # Toda requisição (página e API) passa por esta função no Vercel; a
    # própria FastAPI decide, pelo path, se serve a página ou os endpoints
    # abaixo. Isso evita misturar builds de função Python com build estático
    # no mesmo vercel.json (combinação não suportada pelo Vercel).
    return FileResponse(PUBLIC_DIR / "index.html")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


def _checar_acesso(codigo: Optional[str]) -> None:
    codigo_esperado = os.environ.get("APP_ACCESS_CODE")
    if codigo_esperado and codigo != codigo_esperado:
        raise HTTPException(status_code=401, detail="Código de acesso inválido ou ausente.")


def _validar_uploads(arquivos: list[UploadFile]) -> None:
    if len(arquivos) > MAX_ARQUIVOS:
        raise HTTPException(status_code=400, detail=f"Envie no máximo {MAX_ARQUIVOS} arquivos.")
    for arquivo in arquivos:
        nome = (arquivo.filename or "").lower()
        if not nome.endswith(".csv"):
            raise HTTPException(status_code=400, detail=f"Arquivo '{arquivo.filename}' não é um .csv.")


def _classificar_arquivos(conteudos: dict[str, bytes]) -> dict[str, bytes]:
    """Identifica qual arquivo é qual planilha pelo nome (não pela ordem de envio)."""
    mapeado: dict[str, bytes] = {}
    for nome, dados in conteudos.items():
        if "venda" in nome:
            mapeado["vendas"] = dados
        elif "estoque" in nome:
            mapeado["estoque"] = dados
        elif "fornecedor" in nome:
            mapeado["fornecedores"] = dados
    return mapeado


def _parse_json_seguro(texto: str, padrao):
    try:
        return json.loads(texto) if texto else padrao
    except (json.JSONDecodeError, TypeError):
        return padrao


@app.post("/api/chat")
async def chat(
    message: str = Form(""),
    files: list[UploadFile] = File(default=[]),
    history: str = Form("[]"),
    analysis_context: str = Form("null"),
    x_access_code: Optional[str] = Header(default=None, alias="X-Access-Code"),
) -> JSONResponse:
    _checar_acesso(x_access_code)

    historico = _parse_json_seguro(history, [])
    contexto_anterior = _parse_json_seguro(analysis_context, None)
    modo = "anthropic" if os.environ.get("ANTHROPIC_API_KEY") else "mock"

    arquivos_validos = [f for f in files if f is not None and f.filename]
    if arquivos_validos:
        _validar_uploads(arquivos_validos)

        conteudos: dict[str, bytes] = {}
        for arquivo in arquivos_validos:
            dados = await arquivo.read()
            if len(dados) > MAX_BYTES_POR_ARQUIVO:
                raise HTTPException(
                    status_code=400,
                    detail=f"Arquivo '{arquivo.filename}' excede o limite de "
                    f"{MAX_BYTES_POR_ARQUIVO // (1024 * 1024)}MB.",
                )
            conteudos[arquivo.filename.lower()] = dados

        mapeado = _classificar_arquivos(conteudos)
        faltando = {"vendas", "estoque", "fornecedores"} - mapeado.keys()
        if faltando:
            return JSONResponse(
                {
                    "reply": (
                        f"Recebi {len(arquivos_validos)} arquivo(s), mas preciso identificar os "
                        f"três: vendas, estoque e fornecedores. Nomeie os arquivos com essas "
                        f"palavras (ex.: vendas.csv, estoque.csv, fornecedores.csv) e envie de novo. "
                        f"Ainda faltou: {', '.join(sorted(faltando))}."
                    ),
                    "documents": [],
                    "analysis_context": contexto_anterior,
                    "modo": modo,
                }
            )

        try:
            dados_carregados = carregar_dados(
                io.BytesIO(mapeado["vendas"]),
                io.BytesIO(mapeado["estoque"]),
                io.BytesIO(mapeado["fornecedores"]),
            )
        except SchemaError as exc:
            return JSONResponse(
                {
                    "reply": f"As planilhas enviadas têm um problema de formato: {exc}",
                    "documents": [],
                    "analysis_context": contexto_anterior,
                    "modo": modo,
                }
            )

        hoje = dados_carregados.vendas["data"].max() + pd.Timedelta(days=1)
        resultado = analisar_skus(
            dados_carregados.vendas, dados_carregados.estoque, dados_carregados.fornecedores, hoje=hoje
        )
        payload = montar_payload(resultado, hoje)

        try:
            reply, documentos = gerar_analise_e_documentos(payload, message, historico)
        except Exception as exc:  # erro de API da Anthropic (chave inválida, rate limit, etc.)
            return JSONResponse({"erro": f"Falha ao gerar a análise via IA: {exc}"}, status_code=502)

        return JSONResponse(
            {
                "reply": reply,
                "documents": [{"name": nome, "content": conteudo} for nome, conteudo in documentos.items()],
                "analysis_context": payload,
                "modo": modo,
            }
        )

    # Sem novos arquivos: pergunta de acompanhamento, usando o contexto já calculado (se houver).
    mensagens = historico + [{"role": "user", "content": message}]
    try:
        reply = responder_pergunta_chat(mensagens, contexto_anterior)
    except Exception as exc:
        return JSONResponse({"erro": f"Falha ao responder via IA: {exc}"}, status_code=502)

    return JSONResponse(
        {
            "reply": reply,
            "documents": [],
            "analysis_context": contexto_anterior,
            "modo": modo,
        }
    )


@app.get("/api/report")
def report(x_access_code: Optional[str] = Header(default=None, alias="X-Access-Code")) -> JSONResponse:
    """Endpoint legado: gera o relatório único (mesmo formato da CLI)."""
    _checar_acesso(x_access_code)

    try:
        dados = carregar_dados(
            ROOT_DIR / "data" / "vendas.csv",
            ROOT_DIR / "data" / "estoque.csv",
            ROOT_DIR / "data" / "fornecedores.csv",
        )
    except SchemaError as exc:
        return JSONResponse({"erro": str(exc)}, status_code=400)

    hoje = dados.vendas["data"].max() + pd.Timedelta(days=1)
    resultado = analisar_skus(dados.vendas, dados.estoque, dados.fornecedores, hoje=hoje)

    try:
        markdown = gerar_relatorio_markdown(resultado, hoje)
    except Exception as exc:
        return JSONResponse({"erro": f"Falha ao gerar relatório via IA: {exc}"}, status_code=502)

    return JSONResponse(
        {
            "markdown": markdown,
            "data_referencia": hoje.date().isoformat(),
            "modo": "anthropic" if os.environ.get("ANTHROPIC_API_KEY") else "mock",
        }
    )
