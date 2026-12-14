"""Orçamento de IA por conta (item 3 do plano "Alfred pronto", portão G4).

Regras, em ordem, a cada mensagem do chat:

1. Mensagem com mais de 4.000 caracteres é recusada antes de tudo.
2. Uma conta tem no máximo 1 chat e 1 análise (mensagem com planilhas) em
   andamento ao mesmo tempo (trava no Redis com prazo de validade).
3. Cotas por plano: mensagens por dia, análises por dia e mensagens por
   minuto (tabela PLANOS).
4. Teto mensal de gasto com IA = 20% do preço do plano (Recruta: R$ 1),
   nunca ultrapassado. O "orçamento" que o usuário vê (100%) é esse teto
   dividido por 1,25: até 80% dele a resposta usa o modelo principal; de 80%
   a 100%, continua no principal com um aviso; passou de 100%, só Haiku, até
   o teto; no teto, o chat responde só com as contas (sem IA).
5. Disjuntor global: teto de gasto diário somando todas as contas
   (ALFRED_TETO_CUSTO_IA_GLOBAL_DIA_USD, padrão US$ 30) e a chave
   ALFRED_IA_DESLIGADA=1, que desliga a IA para todo mundo.

A conferência e a reserva acontecem num único script Lua no Redis (atômico):
pedidos simultâneos da mesma conta não passam do teto. Depois da chamada, a
reserva é trocada pelo custo real (`acertar`) e cada chamada vira uma linha
na tabela `ia_uso` (só inserção), que é a fonte da verdade do custo.

FALHA FECHADA: sem Redis configurado, ou com o Redis fora do ar, nenhuma
chamada de IA sai (a resposta vem só com as contas). A única exceção é o
modo local (ALFRED_MODO_LOCAL=1, só no próprio computador e nunca em
produção), em que a contagem fica na memória do processo.
"""

from __future__ import annotations

import json
import math
import os
import secrets
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone

from config_ia import MODELO_ECONOMICO
from registro import registrar

MAX_CARACTERES_MENSAGEM = 4000
FRACAO_DO_PRECO = 0.20
LIMIAR_AVISO = 0.80
FOLGA_HAIKU = 0.25
TRAVA_SEGUNDOS = 120

# Planos (decisão provisória, ver avaliacao_comercial/PROGRESSO.md): preços de
# plano_integrado.md; cotas definidas aqui porque plano_escala_1000_5000.md
# (seção 5.1) não está no repositório.
PLANOS: dict[str, dict] = {
    "recruta": {"preco_brl": 0.0, "orcamento_brl": 1.0, "msgs_dia": 3, "analises_dia": 1, "msgs_minuto": 3},
    "cabo": {"preco_brl": 59.0, "msgs_dia": 5, "analises_dia": 2, "msgs_minuto": 4},
    "essencial": {"preco_brl": 147.0, "msgs_dia": 15, "analises_dia": 5, "msgs_minuto": 6},
    "pro_start": {"preco_brl": 297.0, "msgs_dia": 30, "analises_dia": 10, "msgs_minuto": 6},
    "pro": {"preco_brl": 497.0, "msgs_dia": 60, "analises_dia": 20, "msgs_minuto": 8},
}

_SCRIPT_RESERVAR = """
local function num(k) return tonumber(redis.call('GET', k) or '0') end
local reserva_principal, reserva_haiku = tonumber(ARGV[1]), tonumber(ARGV[2])
local orcamento, teto_haiku, teto_global = tonumber(ARGV[3]), tonumber(ARGV[4]), tonumber(ARGV[5])
local cota_msgs, limite_min, e_analise, cota_an = tonumber(ARGV[6]), tonumber(ARGV[7]), ARGV[8], tonumber(ARGV[9])
if num(KEYS[2]) >= cota_msgs then return {'bloqueado', 'cota_mensagens_dia', '0', '0'} end
if num(KEYS[3]) >= limite_min then return {'bloqueado', 'limite_por_minuto', '0', '0'} end
if e_analise == '1' and num(KEYS[5]) >= cota_an then return {'bloqueado', 'cota_analises_dia', '0', '0'} end
local gasto, global = num(KEYS[1]), num(KEYS[4])
if teto_global > 0 and global + reserva_haiku > teto_global then
  return {'bloqueado', 'disjuntor_global', '0', tostring(gasto)}
end
local nivel, reserva
if gasto + reserva_principal <= orcamento and (teto_global <= 0 or global + reserva_principal <= teto_global) then
  nivel, reserva = 'principal', reserva_principal
elseif gasto + reserva_haiku <= teto_haiku then
  nivel, reserva = 'economico', reserva_haiku
else
  return {'bloqueado', 'orcamento_esgotado', '0', tostring(gasto)}
end
redis.call('INCRBYFLOAT', KEYS[1], reserva)
redis.call('EXPIRE', KEYS[1], tonumber(ARGV[10]))
redis.call('INCRBYFLOAT', KEYS[4], reserva)
redis.call('EXPIRE', KEYS[4], 172800)
redis.call('INCR', KEYS[2])
redis.call('EXPIRE', KEYS[2], 172800)
redis.call('INCR', KEYS[3])
redis.call('EXPIRE', KEYS[3], 60)
if e_analise == '1' then
  redis.call('INCR', KEYS[5])
  redis.call('EXPIRE', KEYS[5], 172800)
end
return {nivel, '', tostring(reserva), tostring(gasto + reserva)}
"""

_SCRIPT_SOLTAR = """
if redis.call('GET', KEYS[1]) == ARGV[1] then return redis.call('DEL', KEYS[1]) end
return 0
"""


class RedisIndisponivel(Exception):
    """Sem Redis não há como garantir o teto: a IA fica desligada."""


@dataclass
class Decisao:
    liberada: bool
    modelo: str | None = None
    motivo: str | None = None
    aviso: str | None = None
    plano: str = "recruta"
    reserva_usd: float = 0.0
    travas: list[tuple[str, str]] = field(default_factory=list)
    resposta_bloqueio: str | None = None  # texto para o usuário quando a conta não pode usar o chat agora


# ---------------------------------------------------------------- planos


def _float_env(nome: str, padrao: float) -> float:
    try:
        return max(float(os.environ.get(nome, "") or padrao), 0.0)
    except ValueError:
        return padrao


def cambio_usd_brl() -> float:
    return _float_env("ALFRED_CAMBIO_USD_BRL", 5.50) or 5.50


def plano_da_conta(tenant_id: str) -> str:
    """Plano da conta pelo price_id da assinatura (ALFRED_PLANO_POR_PRICE, JSON
    {"<price_id>": "essencial"}). Sem plano reconhecido: Recruta (falha fechada).
    No modo local, sem cobrança, vale o Pro."""
    from auth import modo_local_ativo

    try:
        from assinatura import cobranca_configurada, obter_assinatura

        if not cobranca_configurada():
            return "pro" if modo_local_ativo() else "recruta"
        price_id = (obter_assinatura(tenant_id) or {}).get("price_id")
    except Exception as exc:  # noqa: BLE001 — sem o plano, vale o menor
        registrar("aviso", "orcamento_ia_plano_indisponivel", excecao=exc)
        return "recruta"
    try:
        mapa = json.loads(os.environ.get("ALFRED_PLANO_POR_PRICE") or "{}")
    except ValueError:
        registrar("aviso", "orcamento_ia_plano_por_price_invalido")
        mapa = {}
    plano = mapa.get(price_id) if price_id else None
    return plano if plano in PLANOS else "recruta"


def orcamento_mensal_brl(plano: str) -> float:
    dados = PLANOS[plano]
    return float(dados.get("orcamento_brl", dados["preco_brl"] * FRACAO_DO_PRECO))


def reserva_usd(modelo: str) -> float:
    """Pior caso de uma mensagem: 25 mil tokens de entrada e 2x o máximo de
    saída do chat (duas rodadas de ferramenta), no preço do modelo. Modelo
    fora da tabela: preço do mais caro, para nunca subestimar."""
    from config_ia import PRECOS_USD_POR_MILHAO
    from ia_prompts import MAX_TOKENS_CHAT

    entrada, saida, _, _ = PRECOS_USD_POR_MILHAO.get(modelo, max(PRECOS_USD_POR_MILHAO.values()))
    return round((25_000 * entrada + 2 * MAX_TOKENS_CHAT * saida) / 1_000_000, 6)


# ---------------------------------------------------------------- armazenamento


class _Memoria:
    """Mesma lógica do script Lua, para o modo local (um processo só)."""

    def __init__(self):
        self.dados: dict[str, tuple[str, float]] = {}
        self.trava = threading.Lock()

    def _get(self, k):
        valor, expira = self.dados.get(k, (None, 0))
        if valor is None or (expira and expira < time.time()):
            self.dados.pop(k, None)
            return None
        return valor

    def _set(self, k, v, ttl):
        self.dados[k] = (str(v), time.time() + ttl if ttl else 0)

    def executar(self, comandos: list[list]) -> list:
        with self.trava:
            return [self._um(c) for c in comandos]

    def _um(self, c):
        op = c[0].upper()
        if op == "GET":
            return self._get(c[1])
        if op == "SET":  # SET k v NX EX ttl
            if "NX" in c and self._get(c[1]) is not None:
                return None
            self._set(c[1], c[2], int(c[c.index("EX") + 1]) if "EX" in c else 0)
            return "OK"
        if op == "INCRBYFLOAT":
            novo = float(self._get(c[1]) or 0) + float(c[2])
            _, expira = self.dados.get(c[1], (None, 0))
            self.dados[c[1]] = (repr(novo), expira)
            return repr(novo)
        if op == "EVALRESERVAR":
            return self._reservar(c[1:6], c[6:])
        if op == "EVALSOLTAR":
            if self._get(c[1]) == c[2]:
                self.dados.pop(c[1], None)
                return 1
            return 0
        raise ValueError(op)

    def _reservar(self, k, a):
        def num(chave):
            return float(self._get(chave) or 0)

        rp, rh, orc, teto_h, teto_g = (float(x) for x in a[:5])
        cota_msgs, limite_min, e_analise, cota_an, ttl_mes = float(a[5]), float(a[6]), a[7], float(a[8]), int(a[9])
        if num(k[1]) >= cota_msgs:
            return ["bloqueado", "cota_mensagens_dia", "0", "0"]
        if num(k[2]) >= limite_min:
            return ["bloqueado", "limite_por_minuto", "0", "0"]
        if e_analise == "1" and num(k[4]) >= cota_an:
            return ["bloqueado", "cota_analises_dia", "0", "0"]
        gasto, glob = num(k[0]), num(k[3])
        if teto_g > 0 and glob + rh > teto_g:
            return ["bloqueado", "disjuntor_global", "0", str(gasto)]
        if gasto + rp <= orc and (teto_g <= 0 or glob + rp <= teto_g):
            nivel, reserva = "principal", rp
        elif gasto + rh <= teto_h:
            nivel, reserva = "economico", rh
        else:
            return ["bloqueado", "orcamento_esgotado", "0", str(gasto)]
        for chave, delta, ttl in ((k[0], reserva, ttl_mes), (k[3], reserva, 172800), (k[1], 1, 172800), (k[2], 1, 60)):
            self._set(chave, num(chave) + delta, ttl)  # igual ao Redis: EXPIRE renova o prazo
        if e_analise == "1":
            self._set(k[4], num(k[4]) + 1, 172800)
        return [nivel, "", str(reserva), str(gasto + reserva)]


_memoria = _Memoria()


def _executar(comandos: list[list]) -> list:
    """Roda comandos no Redis (Upstash REST). Sem Redis: memória só no modo
    local; senão RedisIndisponivel (falha fechada)."""
    from auth import modo_local_ativo
    from protecao import _enviar_upstash, _redis_configurado

    configurado = _redis_configurado()
    if not configurado:
        if modo_local_ativo():
            return _memoria.executar([_para_memoria(c) for c in comandos])
        raise RedisIndisponivel("Redis não configurado")
    url, token = configurado
    try:
        respostas = _enviar_upstash(url, token, [_para_redis(c) for c in comandos])
    except Exception as exc:  # noqa: BLE001 — rede, timeout, JSON: tudo é "sem Redis"
        raise RedisIndisponivel(str(exc)) from exc
    resultados = []
    for r in respostas:
        if not isinstance(r, dict) or "error" in r:
            raise RedisIndisponivel(str(r.get("error") if isinstance(r, dict) else r))
        resultados.append(r.get("result"))
    return resultados


def _para_redis(c: list) -> list:
    if c[0] == "EVALRESERVAR":
        return ["EVAL", _SCRIPT_RESERVAR, 5, *c[1:]]
    if c[0] == "EVALSOLTAR":
        return ["EVAL", _SCRIPT_SOLTAR, 1, *c[1:]]
    return c


def _para_memoria(c: list) -> list:
    return [str(x) if not isinstance(x, str) else x for x in c]


def limpar() -> None:
    """Só para testes."""
    _memoria.dados.clear()


# ---------------------------------------------------------------- chaves


def _k(*partes: str) -> str:
    return "alfred:ia:" + ":".join(partes)


def _chaves(tenant_id: str) -> list[str]:
    agora = datetime.now(timezone.utc)
    return [
        _k("mes", tenant_id, f"{agora:%Y-%m}"),
        _k("msgs", tenant_id, f"{agora:%Y-%m-%d}"),
        _k("min", tenant_id, f"{agora:%Y-%m-%dT%H:%M}"),
        _k("global", f"{agora:%Y-%m-%d}"),
        _k("analises", tenant_id, f"{agora:%Y-%m-%d}"),
    ]


def _ttl_mes() -> int:
    return 40 * 86400


# ---------------------------------------------------------------- API


_TEXTOS_BLOQUEIO = {
    "mensagem_longa": f"Sua mensagem passou de {MAX_CARACTERES_MENSAGEM:,} caracteres. Resuma e envie de novo.".replace(
        ",", "."
    ),
    "chat_em_andamento": "Já tem uma mensagem sua sendo respondida. Espere ela terminar e envie a próxima.",
    "analise_em_andamento": "Já tem uma análise de planilhas em andamento nesta conta. Espere terminar.",
    "cota_mensagens_dia": "Você usou todas as mensagens com IA do seu plano hoje. Amanhã a cota volta.",
    "limite_por_minuto": "Muitas mensagens em pouco tempo. Espere um minuto e tente de novo.",
    "cota_analises_dia": "Você usou todas as análises de planilha do seu plano hoje. Amanhã a cota volta.",
}


def texto_bloqueio(motivo: str) -> str:
    return _TEXTOS_BLOQUEIO[motivo]


def mensagem_longa(mensagem: str) -> bool:
    return len(mensagem or "") > MAX_CARACTERES_MENSAGEM


def autorizar(tenant_id: str, *, e_analise: bool, modelo_principal: str) -> Decisao:
    """Decide se esta mensagem pode chamar a IA e com qual modelo.

    Devolve `Decisao`. Se `resposta_bloqueio` vier preenchida, o pedido não
    deve ser processado (trava ou cota). Se `liberada` for False sem
    `resposta_bloqueio`, o pedido segue, mas só com as contas (sem IA).
    Sempre chame `encerrar` depois (no finally), para soltar as travas e
    acertar o custo."""
    plano = plano_da_conta(tenant_id)
    decisao = Decisao(liberada=False, plano=plano)
    if os.environ.get("ALFRED_IA_DESLIGADA") == "1":
        decisao.motivo = "ia_desligada"
        return decisao
    dados = PLANOS[plano]
    try:
        for tipo in ("chat",) + (("analise",) if e_analise else ()):
            chave, valor = _k("trava", tipo, tenant_id), secrets.token_hex(8)
            if _executar([["SET", chave, valor, "NX", "EX", TRAVA_SEGUNDOS]])[0] is None:
                motivo = "chat_em_andamento" if tipo == "chat" else "analise_em_andamento"
                decisao.motivo, decisao.resposta_bloqueio = motivo, _TEXTOS_BLOQUEIO[motivo]
                return decisao
            decisao.travas.append((chave, valor))

        # Teto duro do mês = 20% do preço. O modelo principal usa até
        # teto/(1+folga) (o "100%" que o usuário vê); dali ao teto, só Haiku.
        teto_usd = orcamento_mensal_brl(plano) / cambio_usd_brl()
        orcamento_usd = teto_usd / (1 + FOLGA_HAIKU)
        teto_global = _float_env("ALFRED_TETO_CUSTO_IA_GLOBAL_DIA_USD", 30.0)
        args = [
            reserva_usd(modelo_principal),
            reserva_usd(MODELO_ECONOMICO),
            orcamento_usd,
            teto_usd,
            teto_global,
            dados["msgs_dia"],
            dados["msgs_minuto"],
            "1" if e_analise else "0",
            dados["analises_dia"],
            _ttl_mes(),
        ]
        nivel, motivo, reserva, gasto = _executar([["EVALRESERVAR", *_chaves(tenant_id), *args]])[0]
    except RedisIndisponivel as exc:
        registrar("erro", "orcamento_ia_sem_redis", excecao=exc)
        decisao.motivo = "sem_redis"
        return decisao

    if nivel == "bloqueado":
        decisao.motivo = motivo
        decisao.resposta_bloqueio = _TEXTOS_BLOQUEIO.get(motivo)
        if motivo in ("orcamento_esgotado", "disjuntor_global"):
            decisao.resposta_bloqueio = None  # segue só com as contas
        return decisao

    decisao.liberada = True
    decisao.reserva_usd = float(reserva)
    decisao.modelo = modelo_principal if nivel == "principal" else MODELO_ECONOMICO
    uso = float(gasto) / orcamento_usd if orcamento_usd > 0 else math.inf
    if nivel == "economico":
        decisao.aviso = (
            "O orçamento de IA do seu plano neste mês acabou: estou usando o modelo econômico até a folga terminar. "
            "Depois disso, as respostas vêm só com as contas, sem texto da IA."
        )
    elif uso >= LIMIAR_AVISO:
        decisao.aviso = f"Você já usou {min(uso, 1):.0%} do orçamento de IA do seu plano neste mês."
    return decisao


def encerrar(tenant_id: str, decisao: Decisao, custo_real_usd: float | None, chamou_ia: bool) -> None:
    """Troca a reserva pelo custo real e solta as travas. Se a IA foi chamada
    e o custo é desconhecido, a reserva inteira fica cobrada (falha fechada)."""
    try:
        if decisao.liberada and decisao.reserva_usd:
            if not chamou_ia:
                real = 0.0
            elif custo_real_usd is None:
                real = decisao.reserva_usd
            else:
                real = float(custo_real_usd)
            diferenca = real - decisao.reserva_usd
            if abs(diferenca) > 1e-9:
                chaves = _chaves(tenant_id)
                _executar([["INCRBYFLOAT", chaves[0], diferenca], ["INCRBYFLOAT", chaves[3], diferenca]])
        if decisao.travas:
            _executar([["EVALSOLTAR", chave, valor] for chave, valor in decisao.travas])
    except RedisIndisponivel as exc:
        # As travas expiram sozinhas (TRAVA_SEGUNDOS); a reserva fica cobrada.
        registrar("erro", "orcamento_ia_acerto_sem_redis", excecao=exc)


def gasto_mes_usd(tenant_id: str) -> float:
    return float(_executar([["GET", _chaves(tenant_id)[0]]])[0] or 0)


def registrar_uso(tenant_id: str, decisao: Decisao, uso: dict) -> None:
    """Grava a chamada na tabela `ia_uso` (só inserção; fonte da verdade do
    custo). Best-effort: sem Supabase, fica só no registro do servidor."""
    if not uso or not uso.get("chamadas"):
        return
    linha = {
        "tenant_id": tenant_id,
        "plano": decisao.plano,
        "modelo": uso.get("modelo"),
        "chamadas": int(uso.get("chamadas") or 0),
        "tokens_entrada": int(uso.get("tokens_entrada") or 0),
        "tokens_saida": int(uso.get("tokens_saida") or 0),
        "tokens_cache_leitura": int(uso.get("tokens_cache_leitura") or 0),
        "tokens_cache_escrita": int(uso.get("tokens_cache_escrita") or 0),
        "custo_usd": uso.get("custo_estimado_usd"),
        "reserva_usd": decisao.reserva_usd,
    }
    try:
        from historico import _obter_client

        client = _obter_client()
        if client is None:
            return
        client.table("ia_uso").insert(linha).execute()
    except Exception as exc:  # noqa: BLE001 — o custo já está no Redis e no registro
        registrar("erro", "ia_uso_gravacao_falhou", excecao=exc)
