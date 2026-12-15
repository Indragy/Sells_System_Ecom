"""G8 (LGPD, parte de código): exclusão ao cancelar e prazo de retenção.

Duas rotinas, chamadas uma vez por dia pelo agendador
(`/api/interno/retencao`, com `CRON_SECRET`):

- `excluir_contas_canceladas`: assinatura cancelada (status `canceled` no
  Stripe) há mais de `ALFRED_DIAS_EXCLUSAO_APOS_CANCELAR` dias (padrão 30,
  de 0 a 90) tem todos os dados da empresa apagados, inclusive as planilhas
  ainda no Storage. Inadimplência não é cancelamento (vira Recruta, item 4).
  O login fica: a pessoa pode voltar a assinar, começando do zero.
- `aplicar_retencao`: registros técnicos com mais de `ALFRED_RETENCAO_MESES`
  meses (padrão 12, de 1 a 12) são apagados: `chat_logs`,
  `snapshots_importacao` e `analise_jobs` (com os arquivos no Storage).
  O histórico de pedidos, as decisões de compra e os parâmetros ficam
  enquanto a conta existir: são a base da previsão (que usa até 18 meses)
  e a pessoa os apaga quando quiser (Conta → Excluir conta).

Cada execução vira uma linha na trilha de auditoria (`dados_excluidos`,
`retencao_aplicada`), só com metadados. `ia_uso` e `audit_log` não são
apagados aqui: não têm dado pessoal e são o registro de custo e de auditoria.
"""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

import auditoria
from historico import HistoricoIndisponivel, _obter_client
from registro import registrar

MESES_PADRAO, MESES_MIN, MESES_MAX = 12, 1, 12
DIAS_EXCLUSAO_PADRAO, DIAS_EXCLUSAO_MAX = 30, 90

# Toda tabela com dado de cliente (todas têm tenant_id; ver supabase/migrations).
TABELAS_DO_CLIENTE = (
    "pedidos_historico",
    "snapshots_importacao",
    "chat_logs",
    "decisoes_compra",
    "dados_empresa",
    "analise_jobs",
    "assinaturas",
)
TABELAS_COM_PRAZO = ("chat_logs", "snapshots_importacao", "analise_jobs")
ATOR_SISTEMA = "sistema"


def _inteiro_env(nome: str, padrao: int, minimo: int, maximo: int) -> int:
    bruto = (os.environ.get(nome) or "").strip()
    try:
        valor = int(bruto)
    except ValueError:
        return padrao
    return max(minimo, min(maximo, valor))


def meses_retencao() -> int:
    return _inteiro_env("ALFRED_RETENCAO_MESES", MESES_PADRAO, MESES_MIN, MESES_MAX)


def dias_exclusao_apos_cancelar() -> int:
    return _inteiro_env("ALFRED_DIAS_EXCLUSAO_APOS_CANCELAR", DIAS_EXCLUSAO_PADRAO, 0, DIAS_EXCLUSAO_MAX)


def _menos_meses(agora: datetime, meses: int) -> datetime:
    ano, mes = divmod(agora.year * 12 + agora.month - 1 - meses, 12)
    mes += 1
    dia = agora.day
    while True:
        try:
            return agora.replace(year=ano, month=mes, day=dia)
        except ValueError:
            dia -= 1  # 31/03 menos 1 mês = 28 ou 29/02


def _client():
    client = _obter_client()
    if client is None:
        raise HistoricoIndisponivel("Banco não configurado (SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY).")
    return client


def _remover_arquivos(client, jobs: list[dict]) -> int:
    from fila_analises import BUCKET

    caminhos = [c for job in jobs for c in (job.get("arquivos") or []) if isinstance(c, str)]
    if caminhos:
        # Erro aqui interrompe a exclusão (o agendador tenta de novo amanhã):
        # melhor do que apagar a linha e perder o caminho do arquivo.
        client.storage.from_(BUCKET).remove(caminhos)
    return len(caminhos)


def apagar_dados_da_empresa(client, tenant_id: str) -> list[str]:
    """Apaga as planilhas no Storage e todas as linhas da empresa. Devolve as
    tabelas limpas. Assinaturas por último: se algo falhar antes, a rotina
    acha a conta de novo na próxima execução."""
    jobs = client.table("analise_jobs").select("id, arquivos").eq("tenant_id", tenant_id).execute().data or []
    _remover_arquivos(client, jobs)
    for tabela in TABELAS_DO_CLIENTE:
        client.table(tabela).delete().eq("tenant_id", tenant_id).execute()
    return list(TABELAS_DO_CLIENTE)


def _data(valor) -> datetime | None:
    if isinstance(valor, datetime):
        return valor if valor.tzinfo else valor.replace(tzinfo=timezone.utc)
    if not isinstance(valor, str) or not valor:
        return None
    try:
        lida = datetime.fromisoformat(valor.replace("Z", "+00:00"))
    except ValueError:
        return None
    return lida if lida.tzinfo else lida.replace(tzinfo=timezone.utc)


def excluir_contas_canceladas(agora: datetime | None = None) -> dict:
    agora = agora or datetime.now(timezone.utc)
    dias = dias_exclusao_apos_cancelar()
    limite = agora - timedelta(days=dias)
    client = _client()
    canceladas = (
        client.table("assinaturas").select("tenant_id, status, atualizado_em").eq("status", "canceled").execute().data
        or []
    )
    excluidas: list[str] = []
    for linha in canceladas:
        quando = _data(linha.get("atualizado_em"))
        # Sem data confiável não apaga (dado destrutivo: na dúvida, espera).
        if quando is None or quando > limite:
            continue
        tenant_id = str(linha["tenant_id"])
        tabelas = apagar_dados_da_empresa(client, tenant_id)
        auditoria.registrar_acao(
            tenant_id,
            "dados_excluidos",
            ator=ATOR_SISTEMA,
            detalhes={"origem": "cancelamento", "tabelas": tabelas, "n": dias},
        )
        excluidas.append(tenant_id)
    if excluidas:
        registrar("info", "dados_excluidos_apos_cancelamento", contas=len(excluidas), dias=dias)
    return {"contas": excluidas, "dias_apos_cancelar": dias}


def aplicar_retencao(agora: datetime | None = None) -> dict:
    agora = agora or datetime.now(timezone.utc)
    meses = meses_retencao()
    limite = _menos_meses(agora, meses).isoformat()
    client = _client()
    apagadas: dict[str, int] = {}
    for tabela in TABELAS_COM_PRAZO:
        if tabela == "analise_jobs":
            antigos = client.table(tabela).select("id, arquivos").lt("criado_em", limite).execute().data or []
            _remover_arquivos(client, antigos)
        resposta = client.table(tabela).delete().lt("criado_em", limite).execute()
        apagadas[tabela] = len(resposta.data or [])
    total = sum(apagadas.values())
    auditoria.registrar_acao(
        ATOR_SISTEMA,
        "retencao_aplicada",
        ator=ATOR_SISTEMA,
        detalhes={"meses": meses, "linhas": total, "tabelas": [t for t, n in apagadas.items() if n]},
    )
    registrar("info", "retencao_aplicada", meses=meses, linhas=total)
    return {"meses": meses, "linhas": total, "por_tabela": apagadas}
