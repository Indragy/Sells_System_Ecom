"""Cofre do Alfred: guarda segredos e dados pessoais CIFRADOS em repouso.

- Credenciais de integração da empresa (tokens OAuth do Mercado Livre, da
  Shopee, chave do Upseller): só entram, nunca saem pela API (a tela vê o
  valor mascarado), nunca vão para a IA. Revogar apaga; salvar de novo rotaciona.
- Contatos de fornecedores (dado pessoal na LGPD): cifrados com `cifrar`.

AES-256-GCM (pacote `cryptography`). A chave vem de ALFRED_CHAVE_COFRE
(≥ 32 caracteres, no cofre de variáveis da Vercel). No modo local, sem a
variável, é criada uma chave aleatória em ~/.alfred/chave_cofre (só o dono
lê). O texto cifrado é amarrado à empresa e ao nome do campo (dado
associado): copiar o blob de uma empresa para outra não decifra.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
from datetime import datetime, timezone
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

import dados_empresa
from auth import modo_local_ativo

SERVICOS = ("mercado_livre", "shopee", "upseller")
_PREFIXO = "cofre_"


class CofreIndisponivel(RuntimeError):
    pass


def _arquivo_chave_local() -> Path:
    return Path(os.environ.get("ALFRED_DIR_DADOS_LOCAIS") or Path.home() / ".alfred" / "dados") / "chave_cofre"


def _chave() -> bytes:
    bruta = os.environ.get("ALFRED_CHAVE_COFRE", "")
    if not bruta:
        if not modo_local_ativo():
            raise CofreIndisponivel("ALFRED_CHAVE_COFRE não configurada: o cofre fica desligado.")
        arquivo = _arquivo_chave_local()
        if not arquivo.exists():
            arquivo.parent.mkdir(parents=True, exist_ok=True)
            arquivo.write_text(secrets.token_urlsafe(48))
            arquivo.chmod(0o600)
        bruta = arquivo.read_text().strip()
    return derivar_chave(bruta)


def derivar_chave(bruta: str) -> bytes:
    """Chave AES-256 a partir do texto da variável (usada também na troca de chave)."""
    if len(bruta) < 32:
        raise CofreIndisponivel("ALFRED_CHAVE_COFRE precisa ter pelo menos 32 caracteres.")
    return hashlib.sha256(bruta.encode()).digest()


def cifrar(tenant_id: str, rotulo: str, valor: object, chave: bytes | None = None) -> dict:
    nonce = os.urandom(12)
    dados = AESGCM(chave or _chave()).encrypt(nonce, json.dumps(valor).encode(), f"{tenant_id}|{rotulo}".encode())
    return {"v": 1, "nonce": base64.b64encode(nonce).decode(), "dados": base64.b64encode(dados).decode()}


def decifrar(tenant_id: str, rotulo: str, blob: dict, chave: bytes | None = None) -> object:
    texto = AESGCM(chave or _chave()).decrypt(
        base64.b64decode(blob["nonce"]), base64.b64decode(blob["dados"]), f"{tenant_id}|{rotulo}".encode()
    )
    return json.loads(texto)


def mascarar(valor: str) -> str:
    valor = str(valor or "")
    return f"{valor[:4]}…{valor[-4:]}" if len(valor) > 12 else "…"


def _validar_servico(servico: str) -> str:
    if servico not in SERVICOS:
        raise ValueError(f"Integração desconhecida. Use uma destas: {', '.join(SERVICOS)}.")
    return servico


def guardar_credencial(tenant_id: str, servico: str, credencial: dict) -> dict:
    """Salva (ou rotaciona) a credencial. Devolve só o resumo mascarado."""
    _validar_servico(servico)
    if not isinstance(credencial, dict) or not any(isinstance(v, str) and v.strip() for v in credencial.values()):
        raise ValueError("Informe o token ou a chave da integração.")
    limpa = {k: str(v).strip() for k, v in credencial.items() if k in ("access_token", "refresh_token", "chave") and v}
    principal = limpa.get("access_token") or limpa.get("chave") or ""
    registro = {
        **cifrar(tenant_id, servico, limpa),
        "mascara": mascarar(principal),
        "atualizado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    dados_empresa.gravar(tenant_id, _PREFIXO + servico, registro)
    return {
        "servico": servico,
        "configurada": True,
        "mascara": registro["mascara"],
        "atualizado_em": registro["atualizado_em"],
    }


def ler_credencial(tenant_id: str, servico: str) -> dict | None:
    """Só para o backend chamar a integração. Nunca devolver ao navegador nem à IA."""
    registro = dados_empresa.ler(tenant_id, _PREFIXO + _validar_servico(servico))
    if not isinstance(registro, dict) or not registro.get("dados"):
        return None
    return decifrar(tenant_id, servico, registro)


def revogar_credencial(tenant_id: str, servico: str) -> None:
    """Apaga a credencial do Alfred (revogue também no painel do marketplace)."""
    dados_empresa.gravar(
        tenant_id,
        _PREFIXO + _validar_servico(servico),
        {"revogada_em": datetime.now(timezone.utc).isoformat(timespec="seconds")},
    )


def resumo_integracoes(tenant_id: str) -> list[dict]:
    resumo = []
    for servico in SERVICOS:
        registro = dados_empresa.ler(tenant_id, _PREFIXO + servico) or {}
        resumo.append(
            {
                "servico": servico,
                "configurada": bool(registro.get("dados")),
                "mascara": registro.get("mascara") if registro.get("dados") else None,
                "atualizado_em": registro.get("atualizado_em") or registro.get("revogada_em"),
            }
        )
    return resumo
