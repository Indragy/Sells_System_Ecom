"""
Registro leve de conversas (pergunta + resposta) do chat, para permitir
melhoria retroativa do prompt: sem isso, cada conversa desaparece quando a
aba fecha e não sobra nenhum dado real para revisar depois — nem para achar
padrões de erro, nem para montar um conjunto de avaliação (eval) a partir de
interações reais em vez de casos inventados de memória.

Best-effort por design: levanta `HistoricoIndisponivel` quando o Supabase
não está configurado (mesmo contrato de historico.py) para quem chama
decidir como tratar — nunca deve derrubar a resposta do chat por causa de
uma falha de logging (ver api/index.py).

Escopo deliberadamente mínimo: grava só a mensagem do usuário e a resposta
em texto, nunca o conteúdo das planilhas nem o payload de análise completo
— isso não é um backup de dados de negócio, é só material para revisar
depois que tipo de pergunta o Alfred respondeu bem ou mal.
"""
from __future__ import annotations

from historico import HistoricoIndisponivel, _obter_client


def registrar_interacao(
    mensagem_usuario: str,
    resposta_ia: str,
    modo: str,
    gerou_documentos: bool,
    periodo_historico_solicitado: str | None,
    teve_analise_contexto: bool,
) -> None:
    """Grava uma interação de chat na tabela `chat_logs`. Levanta
    `HistoricoIndisponivel` quando SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY não
    estão configuradas — quem chama (api/index.py) trata isso como
    best-effort, igual ao upsert do histórico de pedidos."""
    client = _obter_client()
    if client is None:
        raise HistoricoIndisponivel(
            "Registro de conversas não configurado: defina SUPABASE_URL e "
            "SUPABASE_SERVICE_ROLE_KEY nas variáveis de ambiente para ativar "
            "esse recurso. O chat continua funcionando normalmente sem ele."
        )

    client.table("chat_logs").insert(
        {
            "mensagem_usuario": mensagem_usuario or "",
            "resposta_ia": resposta_ia or "",
            "modo": modo,
            "gerou_documentos": gerou_documentos,
            "periodo_historico_solicitado": periodo_historico_solicitado,
            "teve_analise_contexto": teve_analise_contexto,
        }
    ).execute()


def obter_estatisticas(limite_periodos: int = 5) -> dict:
    """Estatísticas agregadas de uso do chat, para o dashboard: total de
    interações, quebra por modo (anthropic/mock), quantas geraram documentos,
    quantas consultaram o histórico por período, e os períodos mais
    perguntados. Levanta `HistoricoIndisponivel` quando o Supabase não está
    configurado (mesmo contrato do restante do módulo)."""
    client = _obter_client()
    if client is None:
        raise HistoricoIndisponivel(
            "Estatísticas de conversas não disponíveis: defina SUPABASE_URL e "
            "SUPABASE_SERVICE_ROLE_KEY nas variáveis de ambiente."
        )

    resposta = (
        client.table("chat_logs").select("modo, gerou_documentos, periodo_historico_solicitado").execute()
    )
    linhas = resposta.data or []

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
