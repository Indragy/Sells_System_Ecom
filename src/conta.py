"""
Direitos do titular (LGPD, art. 18) e páginas legais do Alfred.

- `exportar_dados(usuario)`: tudo o que o Alfred guarda da empresa do
  usuário, em um único JSON (portabilidade/acesso).
- `excluir_conta(usuario)`: apaga todos os dados da empresa em todas as
  tabelas, cancela a assinatura no Stripe na hora (sem nova cobrança) e
  remove o usuário do Supabase Auth. Sem volta.
- `renderizar_pagina_legal(nome)`: Termos e Privacidade com os dados reais
  da empresa controladora vindos de variáveis de ambiente — nunca um CNPJ
  ou e-mail inventado (em produção o app não sobe sem eles).
"""

from __future__ import annotations

import html
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from auth import Usuario
from historico import HistoricoIndisponivel, _obter_client

# Toda tabela com dado de cliente (todas têm tenant_id; ver supabase/migrations).
# dados_empresa: parâmetros, perfil, fornecedores e contatos (cifrados), credenciais
# de integração (cifradas — exportadas assim, nunca em claro) e rascunhos.
TABELAS_DO_CLIENTE = (
    "pedidos_historico",
    "snapshots_importacao",
    "chat_logs",
    "decisoes_compra",
    "dados_empresa",
    "assinaturas",
)

VERSAO_DOCUMENTOS_LEGAIS = "2026-11-03"
VIGENCIA_DOCUMENTOS_LEGAIS = "3 de novembro de 2026"

# Dados da empresa que aparecem nos Termos e na Política de Privacidade.
VARIAVEIS_EMPRESA = {
    "RAZAO_SOCIAL": "ALFRED_EMPRESA_RAZAO_SOCIAL",
    "CNPJ": "ALFRED_EMPRESA_CNPJ",
    "ENDERECO": "ALFRED_EMPRESA_ENDERECO",
    "NOME_DPO": "ALFRED_DPO_NOME",
    "EMAIL_DPO": "ALFRED_DPO_EMAIL",
    "EMAIL_SUPORTE": "ALFRED_EMAIL_SUPORTE",
}

_PAGINAS = {
    "termos": (
        "Termos de Uso",
        "Termos de Uso do Alfred: assinatura, cancelamento, responsabilidades e uso dos dados.",
    ),
    "privacidade": (
        "Política de Privacidade",
        "Como o Alfred trata dados pessoais, com quem compartilha e como exercer seus direitos na LGPD.",
    ),
    "ajuda": (
        "Ajuda",
        "Como preparar as planilhas, perguntas frequentes e contato do suporte do Alfred.",
    ),
}


def _client():
    client = _obter_client()
    if client is None:
        raise HistoricoIndisponivel("Banco não configurado (SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY).")
    return client


def _todas_as_linhas(client, tabela: str, tenant_id: str) -> list[dict]:
    linhas: list[dict] = []
    inicio, pagina = 0, 1000
    while True:
        resposta = (
            client.table(tabela).select("*").eq("tenant_id", tenant_id).range(inicio, inicio + pagina - 1).execute()
        )
        lote = resposta.data or []
        linhas.extend(lote)
        if len(lote) < pagina:
            return linhas
        inicio += pagina


def exportar_dados(usuario: Usuario) -> bytes:
    client = _client()
    conteudo = {
        "exportado_em": datetime.now(timezone.utc).isoformat(),
        "conta": {"id": usuario.id, "email": usuario.email},
        "dados": {tabela: _todas_as_linhas(client, tabela, usuario.tenant_id) for tabela in TABELAS_DO_CLIENTE},
        "observacao": (
            "As conversas com o Alfred não são guardadas no servidor (ficam só no navegador). "
            "Dados de cartão ficam com o Stripe e aparecem nas faturas em Conta → Gerenciar assinatura."
        ),
    }
    return json.dumps(conteudo, ensure_ascii=False, indent=2, default=str).encode("utf-8")


def _cancelar_assinatura_stripe(client, tenant_id: str) -> None:
    if not os.environ.get("STRIPE_SECRET_KEY"):
        return
    resposta = client.table("assinaturas").select("*").eq("tenant_id", tenant_id).execute()
    for linha in resposta.data or []:
        id_assinatura = linha.get("stripe_subscription_id")
        if id_assinatura and linha.get("status") not in ("canceled", "incomplete_expired"):
            import stripe

            stripe.api_key = os.environ["STRIPE_SECRET_KEY"]
            stripe.Subscription.cancel(id_assinatura)


def _remover_usuario_do_login(id_usuario: str) -> None:
    url = os.environ.get("SUPABASE_URL")
    chave = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not chave:
        return
    requisicao = urllib.request.Request(  # noqa: S310 — URL vem da configuração do servidor (https), nunca do usuário
        f"{url.rstrip('/')}/auth/v1/admin/users/{id_usuario}",
        method="DELETE",
        headers={"apikey": chave, "Authorization": f"Bearer {chave}"},
    )
    try:
        urllib.request.urlopen(requisicao, timeout=10).close()  # noqa: S310 — URL vem da configuração do servidor (https), nunca do usuário
    except urllib.error.HTTPError as exc:
        if exc.code != 404:  # já removido: tudo certo
            raise


def excluir_conta(usuario: Usuario) -> dict:
    """Ordem pensada para nunca cobrar depois da exclusão: primeiro cancela
    no Stripe (se falhar, nada é apagado e o cliente pode tentar de novo),
    depois apaga os dados e por último o login."""
    client = _client()
    _cancelar_assinatura_stripe(client, usuario.tenant_id)
    for tabela in TABELAS_DO_CLIENTE:
        client.table(tabela).delete().eq("tenant_id", usuario.tenant_id).execute()
    _remover_usuario_do_login(usuario.id)
    return {"excluida": True, "tabelas_limpas": list(TABELAS_DO_CLIENTE)}


def dados_empresa_faltando() -> list[str]:
    return [variavel for variavel in VARIAVEIS_EMPRESA.values() if not os.environ.get(variavel)]


def renderizar_pagina_legal(nome: str, pasta_publica: Path) -> str:
    titulo, descricao = _PAGINAS[nome]
    corpo = (pasta_publica / "legal" / f"{nome}.html").read_text(encoding="utf-8")
    pagina = (pasta_publica / "legal.html").read_text(encoding="utf-8").replace("{{CORPO}}", corpo)
    valores = {
        "TITULO": titulo,
        "DESCRICAO": descricao,
        "VERSAO": VERSAO_DOCUMENTOS_LEGAIS,
        "VIGENCIA": VIGENCIA_DOCUMENTOS_LEGAIS,
    }
    for marcador, variavel in VARIAVEIS_EMPRESA.items():
        valores[marcador] = os.environ.get(variavel) or ""
    for marcador, valor in valores.items():
        if valor:
            pagina = pagina.replace("{{" + marcador + "}}", html.escape(valor))
        else:
            # Só em desenvolvimento (produção não sobe sem esses dados).
            pagina = pagina.replace(
                "{{" + marcador + "}}",
                f'<span class="pendente">[{VARIAVEIS_EMPRESA.get(marcador, marcador)} não configurada]</span>',
            )
    return pagina
