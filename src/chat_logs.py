"""
Registro leve de USO do chat (nunca o conteúdo da conversa), para alimentar
as estatísticas do dashboard: quantas interações aconteceram, IA real vs.
modo mock, quantas geraram documentos, quais períodos do histórico foram
mais consultados.

Best-effort por design: levanta `HistoricoIndisponivel` quando o Supabase
não está configurado (mesmo contrato de historico.py) para quem chama
decidir como tratar — nunca deve derrubar a resposta do chat por causa de
uma falha de logging (ver api/index.py).

Escopo deliberadamente mínimo, por ser um sistema demonstrativo: grava só
metadados (modo, se gerou documento, período consultado, timestamp) —
NUNCA o texto da pergunta, da resposta, o conteúdo das planilhas ou o
payload de análise. Não existe motivo para reter o teor de uma conversa que
ninguém vai revisar; o que o dashboard usa é só a contagem por categoria.
"""

from __future__ import annotations

from historico import HistoricoIndisponivel, _obter_client


def registrar_interacao(
    modo: str,
    gerou_documentos: bool,
    periodo_historico_solicitado: str | None,
    teve_analise_contexto: bool,
    *,
    tenant_id: str,
) -> None:
    """Grava só os metadados de uma interação de chat na tabela `chat_logs`
    (nunca a mensagem nem a resposta em si). Levanta `HistoricoIndisponivel`
    quando SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY não estão configuradas —
    quem chama (api/index.py) trata isso como best-effort, igual ao upsert
    do histórico de pedidos."""
    client = _obter_client()
    if client is None:
        raise HistoricoIndisponivel(
            "Registro de conversas não configurado: defina SUPABASE_URL e "
            "SUPABASE_SERVICE_ROLE_KEY nas variáveis de ambiente para ativar "
            "esse recurso. O chat continua funcionando normalmente sem ele."
        )

    client.table("chat_logs").insert(
        {
            "tenant_id": tenant_id,
            "modo": modo,
            "gerou_documentos": gerou_documentos,
            "periodo_historico_solicitado": periodo_historico_solicitado,
            "teve_analise_contexto": teve_analise_contexto,
        }
    ).execute()


def obter_estatisticas(
    limite_periodos: int = 5, desde: str | None = None, ate: str | None = None, *, tenant_id: str
) -> dict:
    """Estatísticas agregadas de uso do chat, para o dashboard: total de
    interações, quebra por modo (anthropic/mock), quantas geraram documentos,
    quantas consultaram o histórico por período, e os períodos mais
    perguntados. Levanta `HistoricoIndisponivel` quando o Supabase não está
    configurado (mesmo contrato do restante do módulo).

    `desde`/`ate` (datas "AAAA-MM-DD", opcionais) filtram pela coluna
    `criado_em`, para o dashboard mostrar só o uso do chat num período — sem
    nenhum dos dois, mostra tudo (comportamento anterior, preservado).
    """
    client = _obter_client()
    if client is None:
        raise HistoricoIndisponivel(
            "Estatísticas de conversas não disponíveis: defina SUPABASE_URL e "
            "SUPABASE_SERVICE_ROLE_KEY nas variáveis de ambiente."
        )

    resposta = (
        client.table("chat_logs")
        .select("modo, gerou_documentos, periodo_historico_solicitado, criado_em")
        .eq("tenant_id", tenant_id)
        .execute()
    )
    linhas = resposta.data or []

    # Comparação de strings funciona porque criado_em vem em ISO-8601
    # (timestamptz do Postgres) — ordena lexicograficamente igual a
    # cronologicamente. Filtra em Python (não no Supabase) de propósito:
    # chat_logs é pequeno por design (só metadados), e assim os testes
    # continuam usando o mesmo cliente falso simples de sempre.
    if desde:
        limite_inicio = f"{desde}T00:00:00"
        linhas = [linha for linha in linhas if (linha.get("criado_em") or "") >= limite_inicio]
    if ate:
        limite_fim = f"{ate}T23:59:59.999999"
        linhas = [linha for linha in linhas if (linha.get("criado_em") or "") <= limite_fim]

    por_modo: dict[str, int] = {}
    com_documentos = 0
    contagem_periodos: dict[str, int] = {}

    for linha in linhas:
        modo = linha.get("modo") or "desconhecido"
        por_modo[modo] = por_modo.get(modo, 0) + 1
        if linha.get("gerou_documentos"):
            com_documentos += 1
        periodo = linha.get("periodo_historico_solicitado")
        if periodo:
            contagem_periodos[periodo] = contagem_periodos.get(periodo, 0) + 1

    periodos_ordenados = sorted(contagem_periodos.items(), key=lambda item: item[1], reverse=True)

    return {
        "total_interacoes": len(linhas),
        "por_modo": por_modo,
        "com_documentos": com_documentos,
        "com_consulta_historico": sum(contagem_periodos.values()),
        "periodos_mais_pedidos": [
            {"periodo": periodo, "contagem": contagem} for periodo, contagem in periodos_ordenados[:limite_periodos]
        ],
    }
