"""
Registro das decisões do comprador (Fase 2 do Alfred).

Cada sugestão do Alfred é guardada junto com o que o comprador decidiu de
fato (aceitou / ajustou / recusou / adiou, quantidade e fornecedor finais,
motivo) e, depois do período, com o resultado real (vendeu / rompeu /
sobrou) — base de avaliação, de RAG e, no futuro, de fine-tuning. NADA
aqui treina modelo: só registra, compara e exporta.

Tolerância a falha (banco pausado/indisponível): `registrar` NUNCA levanta
exceção por causa do banco e nunca perde a sugestão em silêncio — devolve
os registros não gravados em `pendentes`, com um aviso, para quem chamou
(a API -> o navegador) enfileirar e reenviar depois (`/api/decisoes/reenviar`).
O upsert é idempotente por (tenant_id, analise_id, sku), então reenviar
o mesmo registro duas vezes não duplica nada.

Privacidade: os dados pertencem ao cliente (`tenant_id`). Não se grava
nome, CPF, endereço ou outro dado pessoal de cliente final: o snapshot do
contexto só leva campos de uma lista branca (números de estoque/previsão/
compra), o comentário livre passa por um filtro que remove CPF/CNPJ,
e-mail, telefone e CEP, e quem decidiu é gravado como pseudônimo (hash).

Todo número (taxa de aceitação, erro de previsão, resultado do período) é
calculado aqui, em Python determinístico — a IA nunca calcula nada disso.
"""
from __future__ import annotations

import hashlib
import os
import re
import subprocess
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

DECISOES = ("aceitou", "ajustou", "recusou", "adiou")
MOTIVOS = (
    "preco",
    "prazo",
    "fornecedor",
    "orcamento",
    "promocao_planejada",
    "demanda_diferente_da_prevista",
    "outro",
)
ROTULOS_MOTIVOS = {
    "preco": "Preço",
    "prazo": "Prazo",
    "fornecedor": "Fornecedor",
    "orcamento": "Orçamento",
    "promocao_planejada": "Promoção planejada",
    "demanda_diferente_da_prevista": "Demanda diferente da prevista",
    "outro": "Outro",
}
# Decisões que exigem pelo menos um motivo (o "porquê" de não seguir a
# sugestão é justamente o dado mais valioso para melhorar o modelo).
DECISOES_QUE_EXIGEM_MOTIVO = ("ajustou", "recusou")

TENANT_PADRAO = "padrao"
TIMEOUT_BANCO_SEGUNDOS = 5  # banco pausado não pode travar a resposta da API
TAMANHO_MAXIMO_COMENTARIO = 500

# Lista branca do snapshot: só números e rótulos operacionais do SKU.
CAMPOS_CONTEXTO = (
    "produto",
    "categoria",
    "estoque_atual",
    "estoque_minimo",
    "estoque_minimo_origem",
    "velocidade_referencia",
    "velocidade_media_movel",
    "fonte_velocidade",
    "previsao_periodo_dias",
    "previsao_periodo",
    "previsao_pessimista",
    "previsao_otimista",
    "confianca_previsao",
    "metodo_previsao",
    "justificativa_previsao",
    "fatores_aplicados",
    "avisos_previsao",
    "cobertura_dias",
    "data_estimada_ruptura",
    "lead_time_dias",
    "ponto_pedido",
    "fornecedor_recomendado",
    "quantidade_sugerida",
    "quantidade_minima_pedido",
    "custo_unitario",
    "custo_estimado_compra",
    "urgencia",
    "margem_estimada",
)


class DecisaoInvalida(ValueError):
    """Item de decisão inconsistente (mensagem diz qual SKU e por quê)."""


@dataclass
class ResultadoRegistro:
    registrados: int
    pendentes: list[dict] = field(default_factory=list)
    aviso: str | None = None


# ---------------------------------------------------------------------------
# Identificação: tenant, versão, usuário
# ---------------------------------------------------------------------------


def tenant_atual() -> str:
    return os.environ.get("ALFRED_TENANT_ID", "").strip() or TENANT_PADRAO


@lru_cache(maxsize=1)
def versao_alfred() -> str:
    """Commit do código em execução: `VERCEL_GIT_COMMIT_SHA` no deploy,
    `git rev-parse` localmente, ou "desconhecida"."""
    sha = os.environ.get("VERCEL_GIT_COMMIT_SHA", "").strip()
    if sha:
        return sha[:12]
    try:
        saida = subprocess.run(
            ["git", "rev-parse", "--short=12", "HEAD"],
            cwd=Path(__file__).resolve().parent,
            capture_output=True,
            text=True,
            timeout=2,
            check=True,
        )
        return saida.stdout.strip() or "desconhecida"
    except (OSError, subprocess.SubprocessError):
        return "desconhecida"


def pseudonimizar_usuario(identificador: str | None, tenant_id: str) -> str:
    """Pseudônimo estável do usuário (hash com o tenant): o mesmo navegador/
    apelido gera sempre o mesmo id, mas o id não revela quem é."""
    texto = (identificador or "").strip()
    if not texto:
        return "anonimo"
    return "u_" + hashlib.sha256(f"{tenant_id}:{texto}".encode("utf-8")).hexdigest()[:16]


# ---------------------------------------------------------------------------
# Privacidade do comentário livre
# ---------------------------------------------------------------------------

_PADROES_DADO_PESSOAL = [
    re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),  # e-mail
    re.compile(r"\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b"),  # CNPJ
    re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b"),  # CPF
    re.compile(r"(?:\+?55\s?)?\(?\b\d{2}\)?\s?9?\d{4}[-\s]?\d{4}\b"),  # telefone
    re.compile(r"\b\d{5}-\d{3}\b"),  # CEP
]


def remover_dados_pessoais(texto: str | None) -> str | None:
    """Troca CPF/CNPJ, e-mail, telefone e CEP por "[removido]" e limita o
    tamanho. Nomes próprios não são detectáveis com segurança — a interface
    orienta a não escrever dados de cliente no comentário."""
    if texto is None:
        return None
    limpo = str(texto).strip()
    for padrao in _PADROES_DADO_PESSOAL:
        limpo = padrao.sub("[removido]", limpo)
    limpo = limpo[:TAMANHO_MAXIMO_COMENTARIO]
    return limpo or None


# ---------------------------------------------------------------------------
# Montagem e validação dos registros
# ---------------------------------------------------------------------------


def _normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", str(texto).strip().lower()).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "_", texto).strip("_")


def _normalizar_motivos(motivos, sku: str) -> list[str]:
    if motivos is None:
        return []
    if isinstance(motivos, str):
        motivos = [motivos]
    resultado = []
    for motivo in motivos:
        m = _normalizar(motivo)
        if m == "demanda_diferente":
            m = "demanda_diferente_da_prevista"
        if m not in MOTIVOS:
            raise DecisaoInvalida(f"{sku}: motivo desconhecido {motivo!r} (use um de: {', '.join(MOTIVOS)}).")
        if m not in resultado:
            resultado.append(m)
    return resultado


def _contexto(sku_payload: dict) -> dict:
    return {campo: sku_payload.get(campo) for campo in CAMPOS_CONTEXTO if campo in sku_payload}


def montar_registros(
    payload: dict,
    itens: list[dict],
    usuario: str | None = None,
    tenant_id: str | None = None,
) -> list[dict]:
    """Converte as decisões do comprador (`itens`) em registros prontos para
    gravar, usando o payload da análise (o mesmo que a interface recebeu)
    como fonte do snapshot. Um item com `"sku": "*"` aplica a decisão a
    todos os SKUs com compra sugerida que não tenham item próprio — é o
    "aceitar tudo" em um clique, com ajustes por exceção."""
    tenant_id = tenant_id or tenant_atual()
    analise_id = payload.get("analise_id")
    if not analise_id:
        raise DecisaoInvalida("a análise não tem identificador (analise_id); gere a análise novamente.")
    skus = {s["sku"]: s for s in payload.get("skus", [])}
    decidido_por = pseudonimizar_usuario(usuario, tenant_id)

    explicitos = {item.get("sku") for item in itens if item.get("sku") != "*"}
    expandidos: list[dict] = []
    for item in itens:
        if item.get("sku") == "*":
            for sku, dados in skus.items():
                if sku not in explicitos and (dados.get("quantidade_sugerida") or 0) > 0:
                    expandidos.append({**item, "sku": sku})
        else:
            expandidos.append(item)

    registros = []
    vistos: set[str] = set()
    for item in expandidos:
        sku = item.get("sku")
        if sku not in skus:
            raise DecisaoInvalida(f"SKU {sku!r} não está nesta análise.")
        if sku in vistos:
            raise DecisaoInvalida(f"{sku}: mais de uma decisão para o mesmo SKU.")
        vistos.add(sku)
        dados = skus[sku]
        decisao = _normalizar(item.get("decisao", ""))
        if decisao not in DECISOES:
            raise DecisaoInvalida(f"{sku}: decisão {item.get('decisao')!r} inválida (use {', '.join(DECISOES)}).")
        sugerida = int(dados.get("quantidade_sugerida") or 0)
        fornecedor_sugerido = dados.get("fornecedor_recomendado")
        motivos = _normalizar_motivos(item.get("motivos"), sku)
        quantidade = item.get("quantidade_final")
        fornecedor = (item.get("fornecedor_final") or "").strip() or None

        if quantidade is not None:
            try:
                quantidade = int(quantidade)
            except (TypeError, ValueError) as exc:
                raise DecisaoInvalida(f"{sku}: quantidade final inválida {item.get('quantidade_final')!r}.") from exc
            if quantidade < 0:
                raise DecisaoInvalida(f"{sku}: quantidade final não pode ser negativa.")

        if decisao == "aceitou":
            if quantidade not in (None, sugerida) or fornecedor not in (None, fornecedor_sugerido):
                raise DecisaoInvalida(f"{sku}: quantidade/fornecedor diferentes da sugestão — use 'ajustou'.")
            quantidade, fornecedor = sugerida, fornecedor_sugerido
        elif decisao == "ajustou":
            quantidade = sugerida if quantidade is None else quantidade
            fornecedor = fornecedor or fornecedor_sugerido
            if quantidade == sugerida and fornecedor == fornecedor_sugerido:
                raise DecisaoInvalida(f"{sku}: 'ajustou' sem mudar quantidade nem fornecedor — use 'aceitou'.")
        else:  # recusou / adiou: nada comprado agora
            quantidade, fornecedor = 0, None
        if decisao in DECISOES_QUE_EXIGEM_MOTIVO and not motivos:
            raise DecisaoInvalida(f"{sku}: informe pelo menos um motivo para '{decisao}'.")

        registros.append(
            {
                "tenant_id": tenant_id,
                "analise_id": str(analise_id),
                "data_referencia": payload.get("data_referencia"),
                "versao_alfred": versao_alfred(),
                "versao_metodo_previsao": payload.get("versao_metodo_previsao"),
                "sku": sku,
                "categoria": dados.get("categoria"),
                "canal": item.get("canal"),
                "deposito": dados.get("deposito"),
                "contexto": _contexto(dados),
                "quantidade_sugerida": sugerida,
                "fornecedor_sugerido": fornecedor_sugerido,
                "urgencia": dados.get("urgencia"),
                "decisao": decisao,
                "quantidade_final": int(quantidade),
                "fornecedor_final": fornecedor,
                "motivos": motivos,
                "comentario": remover_dados_pessoais(item.get("comentario")),
                "decidido_por": decidido_por,
            }
        )
    return registros


def validar_registros_pendentes(registros: list[dict]) -> list[dict]:
    """Revalida registros que voltaram da fila do navegador antes de
    regravar (não confia no cliente): só os campos conhecidos, enums
    válidos, comentário filtrado, tenant do servidor."""
    campos = {
        "analise_id", "data_referencia", "versao_alfred", "versao_metodo_previsao", "sku", "categoria", "canal",
        "deposito", "contexto", "quantidade_sugerida", "fornecedor_sugerido", "urgencia", "decisao",
        "quantidade_final", "fornecedor_final", "motivos", "comentario", "decidido_por",
    }
    validos = []
    for registro in registros:
        sku = str(registro.get("sku", "?"))
        if registro.get("decisao") not in DECISOES:
            raise DecisaoInvalida(f"{sku}: decisão inválida no registro pendente.")
        limpo = {k: v for k, v in registro.items() if k in campos}
        limpo["motivos"] = _normalizar_motivos(registro.get("motivos"), sku)
        limpo["comentario"] = remover_dados_pessoais(registro.get("comentario"))
        limpo["contexto"] = {k: v for k, v in (registro.get("contexto") or {}).items() if k in CAMPOS_CONTEXTO}
        if int(limpo.get("quantidade_final", -1)) < 0 or not limpo.get("analise_id"):
            raise DecisaoInvalida(f"{sku}: registro pendente incompleto.")
        limpo["tenant_id"] = tenant_atual()
        validos.append(limpo)
    return validos


# ---------------------------------------------------------------------------
# Persistência tolerante a falha
# ---------------------------------------------------------------------------


def _obter_client():
    """Cliente Supabase com timeout curto (banco pausado não pode travar a
    resposta). None quando não configurado."""
    url = os.environ.get("SUPABASE_URL")
    chave = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not chave:
        return None
    from supabase import ClientOptions, create_client  # import tardio: opcional

    return create_client(url, chave, options=ClientOptions(postgrest_client_timeout=TIMEOUT_BANCO_SEGUNDOS))


def registrar(registros: list[dict], client=None) -> ResultadoRegistro:
    """Grava (upsert idempotente) os registros. Nunca levanta exceção por
    causa do banco: se não estiver configurado, pausado ou fora do ar,
    devolve tudo em `pendentes` com um aviso para o usuário."""
    if not registros:
        return ResultadoRegistro(registrados=0)
    try:
        client = client or _obter_client()
    except Exception as exc:  # noqa: BLE001 — qualquer falha de conexão vira pendência, nunca erro
        client, erro = None, exc
    else:
        erro = None
    if client is None:
        motivo = f" ({type(erro).__name__})" if erro else " (SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY não configuradas)"
        return ResultadoRegistro(
            registrados=0,
            pendentes=registros,
            aviso=f"Banco de decisões indisponível{motivo}: {len(registros)} decisão(ões) guardada(s) "
            "neste navegador para envio automático assim que o banco voltar. Nada foi perdido.",
        )
    try:
        client.table("decisoes_compra").upsert(registros, on_conflict="tenant_id,analise_id,sku").execute()
    except Exception as exc:  # noqa: BLE001
        return ResultadoRegistro(
            registrados=0,
            pendentes=registros,
            aviso=f"Não consegui gravar as decisões agora ({type(exc).__name__}: o banco pode estar pausado "
            f"ou fora do ar). {len(registros)} decisão(ões) guardada(s) neste navegador para reenvio "
            "automático. Nada foi perdido.",
        )
    return ResultadoRegistro(registrados=len(registros))
