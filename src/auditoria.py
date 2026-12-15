"""Trilha de auditoria (item 8): quem fez o quê, em quê, e quando.

Grava em `audit_log` (migração 20261215100000, só inserção). Sem Supabase
(modo local e testes) guarda em memória. Nunca guarda conteúdo: os detalhes
passam por `_so_metadados`, que só deixa números, booleanos e textos curtos
de chaves conhecidas — mensagem, planilha, memória e documento ficam fora.

Falhar ao gravar a auditoria não derruba a ação do usuário (vira registro de
erro, que vai ao Sentry): a ação já foi validada e isolada por empresa antes.
"""

from __future__ import annotations

import threading

from registro import registrar

TABELA = "audit_log"
ACOES = frozenset(
    {
        "assinatura_alterada",
        "assinatura_reconciliada",
        "decisoes_registradas",
        "decisoes_fechadas",
        "exportacao",
        "memoria_ensinada",
        "memoria_esquecida",
        "analise_enfileirada",
        "dados_excluidos",
        "retencao_aplicada",
    }
)
_CHAVES_PERMITIDAS = frozenset(
    {
        "plano",
        "plano_anterior",
        "status",
        "quantidade",
        "formato",
        "arquivos",
        "n",
        "tema",
        "origem",
        "tabelas",
        "linhas",
        "id_evento",
        "meses",
    }
)
_MAX_TEXTO = 64

_memoria: list[dict] = []
_trava = threading.Lock()


def _so_metadados(detalhes: dict | None) -> dict:
    saida = {}
    for chave, valor in (detalhes or {}).items():
        if chave not in _CHAVES_PERMITIDAS:
            continue
        if isinstance(valor, bool | int | float) or valor is None:
            saida[chave] = valor
        elif isinstance(valor, str):
            saida[chave] = valor[:_MAX_TEXTO]
        elif isinstance(valor, list | tuple) and all(isinstance(v, str) for v in valor):
            saida[chave] = [v[:_MAX_TEXTO] for v in list(valor)[:20]]
    return saida


def registrar_acao(
    tenant_id: str, acao: str, *, ator: str | None = None, alvo: str | None = None, detalhes: dict | None = None
) -> None:
    if acao not in ACOES:
        raise ValueError(f"Ação de auditoria desconhecida: {acao!r}")
    linha = {
        "tenant_id": str(tenant_id),
        "ator": str(ator or tenant_id)[:128],
        "acao": acao,
        "alvo": None if alvo is None else str(alvo)[:128],
        "detalhes": _so_metadados(detalhes),
    }
    from historico import _obter_client

    client = _obter_client()
    if client is None:
        with _trava:
            _memoria.append(linha)
        return
    try:
        client.table(TABELA).insert(linha).execute()
    except Exception as exc:  # noqa: BLE001 — ver docstring do módulo
        registrar("erro", "auditoria_falhou", excecao=exc, acao=acao)


def listar_memoria(tenant_id: str | None = None) -> list[dict]:
    with _trava:
        return [dict(x) for x in _memoria if tenant_id is None or x["tenant_id"] == tenant_id]


def limpar() -> None:
    with _trava:
        _memoria.clear()
