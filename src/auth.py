"""
Autenticação dos clientes do Alfred (Supabase Auth).

Cada requisição à API traz `Authorization: Bearer <access_token>`, o token
de sessão que o Supabase Auth entrega ao navegador no login (e-mail + senha;
o hash forte das senhas fica a cargo do próprio Supabase Auth, com bcrypt —
o Alfred nunca recebe nem guarda senha). O backend confere o token direto no
Supabase (`GET /auth/v1/user`), que é a fonte da verdade: um token expirado,
revogado no logout ou forjado é recusado ali.

Isolamento por cliente: hoje 1 conta = 1 empresa, então o `tenant_id` de
todo dado gravado/lido é o id do usuário no Supabase Auth. Todo acesso ao
banco em `historico.py`, `chat_logs.py` e `decisoes.py` filtra por esse
`tenant_id` — um cliente nunca enxerga o dado de outro, mesmo que conheça o
id de um registro alheio.

Sem `SUPABASE_URL`/`SUPABASE_ANON_KEY` não há login. Aí só existe o MODO
LOCAL, ligado de propósito com `ALFRED_MODO_LOCAL=1` (o atalho do Windows e
os testes fazem isso): as requisições viram o usuário local `USUARIO_DEV` e
`protecao.py` só atende o próprio computador. Sem login e sem modo local,
nenhuma requisição é atendida e `api/index.py` se recusa a subir — em
qualquer hospedagem (auditoria de 10/11/2026: antes a trava só olhava a
Vercel e o deploy da Cloudflare subia aberto). Em produção na Vercel o modo
local nunca vale.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

# Quanto tempo uma validação positiva fica em cache na memória da função.
# Curto de propósito: logout/revogação passa a valer em no máximo isso.
_CACHE_SEGUNDOS = 60
_TIMEOUT_SEGUNDOS = 5


@dataclass(frozen=True)
class Usuario:
    id: str
    email: str | None
    tenant_id: str


USUARIO_DEV = Usuario(id="dev-local", email=None, tenant_id="default")


class NaoAutenticado(Exception):
    """Token ausente, inválido, expirado ou revogado."""


class AuthIndisponivel(Exception):
    """O Supabase Auth não respondeu — não é culpa do cliente (vira 503)."""


_cache: dict[str, tuple[float, Usuario]] = {}
# Limite do cache numa função de longa duração. Antes era 1.000 e o cache era
# zerado inteiro ao passar disso: com 3.000 contas ativas (item 11), cada
# instância voltava a consultar o Supabase Auth a toda hora.
MAX_CACHE = 20_000


def _podar_cache(cache: dict, agora: float, maximo: int | None = None) -> None:
    """Tira as entradas vencidas e, se ainda passar do limite, as mais antigas."""
    maximo = MAX_CACHE if maximo is None else maximo
    if len(cache) < maximo:
        return
    for chave in [c for c, (validade, _) in cache.items() if validade <= agora]:
        cache.pop(chave, None)
    while len(cache) >= maximo:
        cache.pop(next(iter(cache)))


def auth_configurada() -> bool:
    return bool(os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_ANON_KEY"))


def config_publica() -> dict:
    """O que o navegador precisa para falar com o Supabase Auth. A chave
    `anon` é pública por definição (vai para o navegador em qualquer app
    Supabase); a `service_role` nunca sai do servidor."""
    config: dict = {"auth": False}
    if auth_configurada():
        config = {
            "auth": True,
            "supabase_url": os.environ["SUPABASE_URL"].rstrip("/"),
            "supabase_anon_key": os.environ["SUPABASE_ANON_KEY"],
        }
    # Canal de suporte mostrado ao cliente (e-mail real da empresa; sem ele,
    # o link simplesmente não aparece — nunca um endereço inventado).
    if os.environ.get("ALFRED_EMAIL_SUPORTE"):
        config["email_suporte"] = os.environ["ALFRED_EMAIL_SUPORTE"]
    return config


def _extrair_token(authorization: str | None) -> str:
    if not authorization:
        raise NaoAutenticado("Faça login para continuar.")
    partes = authorization.split(" ", 1)
    if len(partes) != 2 or partes[0].lower() != "bearer" or not partes[1].strip():
        raise NaoAutenticado("Cabeçalho Authorization inválido.")
    return partes[1].strip()


def _consultar_supabase(token: str) -> dict:
    url = os.environ["SUPABASE_URL"].rstrip("/") + "/auth/v1/user"
    requisicao = urllib.request.Request(  # noqa: S310 — URL vem da configuração do servidor (https), nunca do usuário
        url,
        headers={"apikey": os.environ["SUPABASE_ANON_KEY"], "Authorization": f"Bearer {token}"},
    )
    try:
        with urllib.request.urlopen(requisicao, timeout=_TIMEOUT_SEGUNDOS) as resposta:  # noqa: S310 — URL vem da configuração do servidor (https), nunca do usuário
            return json.loads(resposta.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            raise NaoAutenticado("Sessão expirada ou inválida. Entre novamente.") from exc
        raise AuthIndisponivel(f"Supabase Auth respondeu {exc.code}.") from exc
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise AuthIndisponivel("Não consegui falar com o serviço de login.") from exc


def modo_local_ativo() -> bool:
    """Modo sem login, só para o próprio computador. Precisa ser ligado de
    propósito e nunca vale em produção na Vercel."""
    return os.environ.get("ALFRED_MODO_LOCAL") == "1" and os.environ.get("VERCEL_ENV") != "production"


def obter_usuario(authorization: str | None) -> Usuario:
    """Usuário dono da requisição. Levanta `NaoAutenticado` (401) ou
    `AuthIndisponivel` (503)."""
    if not auth_configurada():
        if modo_local_ativo():
            return USUARIO_DEV
        raise AuthIndisponivel("O login não está configurado neste servidor.")

    token = _extrair_token(authorization)
    chave = hashlib.sha256(token.encode("utf-8")).hexdigest()
    agora = time.monotonic()
    em_cache = _cache.get(chave)
    if em_cache and em_cache[0] > agora:
        return em_cache[1]

    dados = _consultar_supabase(token)
    id_usuario = dados.get("id")
    if not id_usuario:
        raise NaoAutenticado("Sessão inválida. Entre novamente.")
    usuario = Usuario(id=id_usuario, email=dados.get("email"), tenant_id=id_usuario)

    _podar_cache(_cache, agora)
    _cache[chave] = (agora + _CACHE_SEGUNDOS, usuario)
    return usuario


def esquecer_token(authorization: str | None) -> None:
    """Remove o token do cache local (chamado no logout)."""
    try:
        token = _extrair_token(authorization)
    except NaoAutenticado:
        return
    _cache.pop(hashlib.sha256(token.encode("utf-8")).hexdigest(), None)
