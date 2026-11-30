"""Rascunhos de conteúdo (roteiros curtos e ideias de criativo). Só
rascunho: o Alfred nunca publica nada. Os textos não trazem preço nem
número inventado — só o que o usuário informou."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import dados_empresa

CHAVE = "rascunhos_conteudo"
MAX_RASCUNHOS = 200
MAX_TEXTO = 4000


def gerar_rascunhos(produto: str, publico: str | None = None, diferencial: str | None = None) -> list[dict]:
    """Roteiros de 15–30 s e ideias de criativo a partir de modelos testados
    (gancho, problema, demonstração, chamada). O usuário edita antes de usar."""
    produto = str(produto or "").strip()[:120]
    if not produto:
        raise ValueError("Informe o produto para gerar os rascunhos.")
    para = f" para {publico.strip()[:80]}" if publico and publico.strip() else ""
    destaque = diferencial.strip()[:160] if diferencial and diferencial.strip() else "[diferencial do produto]"
    roteiros = [
        (
            "Roteiro 1 — antes e depois (15 s)",
            f"Gancho (0–3 s): mostre o problema sem {produto}.\n"
            f"Virada (3–10 s): {produto} em uso{para}; destaque: {destaque}.\n"
            "Chamada (10–15 s): convite para ver o anúncio na loja.",
        ),
        (
            "Roteiro 2 — 3 motivos (20 s)",
            f"Gancho: '3 motivos para ter {produto}'.\n"
            f"1) {destaque}. 2) [motivo 2]. 3) [motivo 3].\nChamada: link na bio / anúncio.",
        ),
        (
            "Roteiro 3 — unboxing (30 s)",
            f"Abertura da embalagem de {produto}, close nos detalhes, primeiro uso{para}.\n"
            "Fale de uma dúvida comum de quem compra e responda. Chamada ao final.",
        ),
    ]
    ideias = [
        ("Ideia de criativo — comparação", f"Imagem lado a lado: o jeito comum x com {produto}."),
        (
            "Ideia de criativo — prova social",
            f"Carrossel com avaliações reais de clientes de {produto} (só as que existirem).",
        ),
        ("Ideia de criativo — demonstração", f"Vídeo curto sem fala mostrando {produto} resolvendo o problema."),
    ]
    return [{"tipo": "roteiro", "titulo": t, "texto": x} for t, x in roteiros] + [
        {"tipo": "ideia_criativo", "titulo": t, "texto": x} for t, x in ideias
    ]


def listar(tenant_id: str) -> list[dict]:
    salvos = dados_empresa.ler(tenant_id, CHAVE)
    return salvos if isinstance(salvos, list) else []


def salvar(tenant_id: str, rascunhos: list[dict], *, produto: str, origem: str) -> list[dict]:
    """Guarda como rascunho (status fixo). Mantém os mais recentes."""
    agora = datetime.now(UTC).isoformat(timespec="seconds")
    novos = []
    for r in rascunhos:
        texto = str(r.get("texto") or "").strip()[:MAX_TEXTO]
        if not texto:
            continue
        novos.append(
            {
                "id": uuid.uuid4().hex[:12],
                "criado_em": agora,
                "produto": str(produto or "")[:120],
                "tipo": str(r.get("tipo") or "roteiro")[:30],
                "titulo": str(r.get("titulo") or "Rascunho")[:120],
                "texto": texto,
                "status": "rascunho",
                "origem": origem,
            }
        )
    if not novos:
        raise ValueError("Nenhum rascunho com texto para salvar.")
    dados_empresa.gravar(tenant_id, CHAVE, (novos + listar(tenant_id))[:MAX_RASCUNHOS])
    return novos


def apagar(tenant_id: str, rascunho_id: str) -> bool:
    atuais = listar(tenant_id)
    restantes = [r for r in atuais if r.get("id") != rascunho_id]
    if len(restantes) == len(atuais):
        return False
    dados_empresa.gravar(tenant_id, CHAVE, restantes)
    return True
