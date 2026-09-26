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
