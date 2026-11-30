"""Guarda pequenos documentos JSON por empresa (parâmetros financeiros,
rascunhos de conteúdo). No Supabase (tabela `dados_empresa`) quando ele está
configurado; senão, num arquivo local — o modo local do Alfred, que só
atende este computador."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from historico import _obter_client

TABELA = "dados_empresa"


def _arquivo_local(tenant_id: str, chave: str) -> Path:
    base = Path(os.environ.get("ALFRED_DIR_DADOS_LOCAIS") or Path.home() / ".alfred" / "dados")
    # O tenant vira hash: nunca entra como caminho (nada de "../").
    pasta = base / hashlib.sha256(tenant_id.encode()).hexdigest()[:24]
    return pasta / f"{chave}.json"


def ler(tenant_id: str, chave: str) -> dict | list | None:
    client = _obter_client()
    if client is not None:
        linhas = (
            client.table(TABELA).select("valor").eq("tenant_id", tenant_id).eq("chave", chave).limit(1).execute().data
        )
        return linhas[0]["valor"] if linhas else None
    arquivo = _arquivo_local(tenant_id, chave)
    if not arquivo.exists():
        return None
    return json.loads(arquivo.read_text(encoding="utf-8"))


def gravar(tenant_id: str, chave: str, valor: dict | list) -> None:
    client = _obter_client()
    if client is not None:
        client.table(TABELA).upsert(
            {"tenant_id": tenant_id, "chave": chave, "valor": valor}, on_conflict="tenant_id,chave"
        ).execute()
        return
    arquivo = _arquivo_local(tenant_id, chave)
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_text(json.dumps(valor, ensure_ascii=False, indent=2), encoding="utf-8")
