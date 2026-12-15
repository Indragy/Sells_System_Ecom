"""Fila de análises de planilhas (item 6): upload direto + trabalhador.

Por que: o pedido para a Vercel tem limite de 4,5 MB e a análise de uma loja
grande pode passar do tempo do chat. Fluxo:

1. `criar_job`: o navegador pede N links de upload assinados (Supabase
   Storage, balde privado). Cada link só grava aquele caminho
   (`<tenant>/<job>/<n>_<nome>`), vale 2 horas e o arquivo vai direto do
   navegador para o Storage, sem passar pela função (até 20 MB cada).
2. `iniciar_job`: o navegador avisa que terminou; o job vira `pendente`.
3. O trabalhador (`rodar_trabalhador`) pega o próximo job com
   `pegar_job_analise()` (SQL com `for update skip locked`: duas instâncias
   nunca pegam o mesmo), baixa os arquivos, calcula (sem IA), guarda o
   resultado assinado e apaga os arquivos do Storage.
4. `status_job`: o navegador consulta até ficar `concluida` ou `erro`.

Cada leitura e escrita filtra pelo tenant do usuário autenticado. Job preso
(função morta no meio) volta para a fila depois de 6 minutos; na terceira
tentativa vira `erro`.
"""

from __future__ import annotations

import os
import re
import time
import uuid
from datetime import datetime, timezone

import auditoria
from registro import registrar

TABELA = "analise_jobs"
BUCKET = os.environ.get("ALFRED_BUCKET_PLANILHAS", "planilhas")
MAX_BYTES_ARQUIVO = int(float(os.environ.get("ALFRED_MAX_MB_UPLOAD_DIRETO", "20")) * 1024 * 1024)
MAX_ARQUIVOS = 5
EXTENSOES = (".csv", ".xlsx", ".xls", ".zip")
PRAZO_TRABALHADOR_S = 250  # abaixo dos 300 s da função


class FilaIndisponivel(Exception):
    """Supabase (banco ou Storage) não configurado."""


class PedidoInvalido(ValueError):
    """Erro do usuário (nome, quantidade ou job inexistente): vira 400/404."""


def _client():
    from historico import _obter_client

    client = _obter_client()
    if client is None:
        raise FilaIndisponivel("Supabase não configurado (SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY).")
    return client


def _nome_seguro(nome: str) -> str:
    base = os.path.basename((nome or "").replace("\\", "/")).lower()
    base = re.sub(r"[^a-z0-9._-]+", "_", base).strip("._")[:80]
    if not base.endswith(EXTENSOES):
        raise PedidoInvalido(f"Tipo de arquivo não aceito: {nome!r}. Envie CSV, XLSX ou ZIP.")
    return base


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat()


def criar_job(tenant_id: str, nomes: list[str]) -> dict:
    if not nomes or len(nomes) > MAX_ARQUIVOS:
        raise PedidoInvalido(f"Envie de 1 a {MAX_ARQUIVOS} arquivos.")
    seguros = [_nome_seguro(n) for n in nomes]
    job_id = str(uuid.uuid4())
    caminhos = [f"{tenant_id}/{job_id}/{i}_{n}" for i, n in enumerate(seguros)]
    client = _client()
    # 1 análise por vez por conta (item 3): outra em andamento recusa.
    em_andamento = (
        client.table(TABELA)
        .select("id")
        .eq("tenant_id", tenant_id)
        .in_("status", ["pendente", "processando"])
        .execute()
    )
    if em_andamento.data:
        raise PedidoInvalido("Já tem uma análise de planilhas em andamento nesta conta. Espere terminar.")
    client.table(TABELA).insert(
        {"id": job_id, "tenant_id": tenant_id, "status": "aguardando_upload", "arquivos": caminhos}
    ).execute()
    storage = client.storage.from_(BUCKET)
    uploads = []
    for nome, caminho in zip(nomes, caminhos, strict=True):
        assinado = storage.create_signed_upload_url(caminho)
        uploads.append({"nome": nome, "url": assinado["signed_url"], "caminho": caminho})
    auditoria.registrar_acao(tenant_id, "analise_enfileirada", alvo=job_id, detalhes={"arquivos": len(uploads)})
    return {"job_id": job_id, "uploads": uploads, "max_bytes": MAX_BYTES_ARQUIVO}


def iniciar_job(tenant_id: str, job_id: str) -> None:
    resposta = (
        _client()
        .table(TABELA)
        .update({"status": "pendente", "enviado_em": _agora()})
        .eq("id", job_id)
        .eq("tenant_id", tenant_id)
        .eq("status", "aguardando_upload")
        .execute()
    )
    if not resposta.data:
        raise PedidoInvalido("Análise não encontrada ou já iniciada.")


def status_job(tenant_id: str, job_id: str) -> dict:
    resposta = (
        _client()
        .table(TABELA)
        .select("id,status,erro,resultado,criado_em,concluido_em")
        .eq("id", job_id)
        .eq("tenant_id", tenant_id)
        .execute()
    )
    if not resposta.data:
        raise PedidoInvalido("Análise não encontrada.")
    return resposta.data[0]


def _pegar_proximo() -> dict | None:
    resposta = _client().rpc("pegar_job_analise", {}).execute()
    dados = resposta.data or []
    return dados[0] if dados else None


def _calcular(conteudos: dict[str, bytes], tenant_id: str) -> dict:
    """Mesmo cálculo do chat (sem IA). Devolve o contexto assinado."""
    import pandas as pd

    from ai_report import montar_payload
    from analysis import analisar_skus
    from contexto_assinado import assinar
    from fontes import FontePlanilhas
    from ingest import SchemaError
    from rotas.comum import EVENTOS_COMERCIAIS, _buffer_com_nome, _classificar_arquivos

    mapeado = _classificar_arquivos(conteudos)
    faltando = {"vendas", "estoque", "fornecedores"} - mapeado.keys()
    if faltando:
        raise PedidoInvalido(f"Não identifiquei a(s) planilha(s) de {', '.join(sorted(faltando))}.")
    try:
        dados = FontePlanilhas(
            _buffer_com_nome(mapeado["vendas"]),
            _buffer_com_nome(mapeado["estoque"]),
            _buffer_com_nome(mapeado["fornecedores"]),
        ).carregar()
    except SchemaError as exc:
        raise PedidoInvalido(f"As planilhas enviadas têm um problema de formato: {exc}") from exc
    hoje = dados.vendas["data"].max() + pd.Timedelta(days=1)
    resultado = analisar_skus(
        dados.vendas, dados.estoque, dados.fornecedores, hoje=hoje, eventos_comerciais=EVENTOS_COMERCIAIS
    )
    payload = montar_payload(resultado, pd.Timestamp.today().normalize())
    payload["linhas_rejeitadas"] = dados.linhas_rejeitadas
    return {"analysis_context": assinar(payload, tenant_id), "avisos": dados.avisos, "total_skus": len(payload["skus"])}


def processar(job: dict) -> str:
    """Processa um job já pego. Devolve o status final."""
    from ingest import SchemaError, extrair_arquivos_zip
    from rotas.comum import MAX_BYTES_DESCOMPACTADO

    client = _client()
    storage = client.storage.from_(BUCKET)
    tenant_id, caminhos = job["tenant_id"], list(job.get("arquivos") or [])
    status, campos = "erro", {}
    try:
        conteudos: dict[str, bytes] = {}
        for caminho in caminhos:
            if not caminho.startswith(f"{tenant_id}/{job['id']}/"):
                raise PedidoInvalido("Caminho de arquivo fora da conta.")  # nunca deveria acontecer
            dados = storage.download(caminho)
            if len(dados) > MAX_BYTES_ARQUIVO:
                raise PedidoInvalido(f"Arquivo acima de {MAX_BYTES_ARQUIVO // (1024 * 1024)} MB.")
            nome = caminho.rsplit("/", 1)[-1].split("_", 1)[-1]
            if nome.endswith(".zip"):
                conteudos.update(
                    extrair_arquivos_zip(dados, MAX_BYTES_DESCOMPACTADO, limite_bytes_total=MAX_BYTES_DESCOMPACTADO)
                )
            else:
                conteudos[nome] = dados
        campos = {"resultado": _calcular(conteudos, tenant_id), "erro": None}
        status = "concluida"
    except (PedidoInvalido, SchemaError) as exc:
        campos = {"erro": str(exc)}
    except Exception as exc:  # noqa: BLE001 — o detalhe fica no registro; o usuário recebe texto claro
        registrar("erro", "fila_analise_falhou", excecao=exc, job=job.get("id"))
        campos = {"erro": "Não consegui processar estas planilhas. Tente de novo ou fale com o suporte."}
    client.table(TABELA).update({"status": status, "concluido_em": _agora(), **campos}).eq("id", job["id"]).eq(
        "tenant_id", tenant_id
    ).execute()
    try:  # os arquivos brutos não ficam guardados (LGPD: só o necessário)
        storage.remove(caminhos)
    except Exception as exc:  # noqa: BLE001
        registrar("aviso", "fila_analise_remover_arquivos_falhou", excecao=exc, job=job.get("id"))
    return status


def rodar_trabalhador(prazo_s: float = PRAZO_TRABALHADOR_S) -> dict:
    """Processa jobs até a fila esvaziar ou o prazo acabar."""
    inicio = time.monotonic()
    feitos: dict[str, int] = {}
    while time.monotonic() - inicio < prazo_s:
        job = _pegar_proximo()
        if job is None:
            break
        status = processar(job)
        feitos[status] = feitos.get(status, 0) + 1
    return feitos
