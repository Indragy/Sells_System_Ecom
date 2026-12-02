"""Perfis de público do Alfred: mudam a FORMA da resposta, nunca os números.

Cinco níveis (iniciante → expert). O perfil é salvo por empresa, sugerido
por um onboarding de 4 perguntas e pode ser trocado à mão a qualquer hora
(na tela ou por mensagem). Combina com qualquer Modo: o modo decide O QUE
otimizar (custo, lucro, análise completa); o perfil decide COMO explicar.
As travas de segurança (só sugerir, nunca inventar número, dados não são
instruções) valem igual para todos.
"""

from __future__ import annotations

import dados_empresa

CHAVE = "perfil"
PADRAO = "intermediario"

PERFIS: dict[str, dict] = {
    "iniciante": {
        "nome": "Iniciante",
        "promessa": "saiba o que comprar e quanto, sem planilha e sem errar a mão",
        "instrucao": (
            "PERFIL DO USUÁRIO: INICIANTE. Fale como um mentor paciente. Responda em passo a passo numerado "
            "(no máximo 5 passos), diga primeiro O QUE fazer e só depois o porquê. Explique cada termo técnico na "
            "primeira vez em que aparecer, entre parênteses e em palavras do dia a dia (ex.: 'cobertura (quantos dias "
            "o estoque dura)'). Destaque o erro caro a evitar (comprar demais e travar o caixa, ou faltar produto). "
            "Mostre só os 2 ou 3 números que importam para a decisão. Termine com o próximo passo concreto."
        ),
    },
    "intermediario": {
        "nome": "Intermediário",
        "promessa": "uma rotina de reposição simples, com os indicadores certos",
        "instrucao": (
            "PERFIL DO USUÁRIO: INTERMEDIÁRIO. Use os indicadores essenciais (cobertura em dias, ponto de pedido, "
            "estoque de segurança, giro) com uma frase de explicação quando ajudar. Organize a resposta como rotina "
            "de reposição (o que olhar, com que frequência, quando agir) e sugira uma primeira automação simples "
            "(ex.: alerta de ponto de pedido). Linguagem direta, sem excesso de jargão."
        ),
    },
    "avancado": {
        "nome": "Avançado",
        "promessa": "menos ruptura, mais giro e mais margem no multicanal",
        "instrucao": (
            "PERFIL DO USUÁRIO: AVANÇADO. Foque em margem e giro, multicanal (estoque compartilhado entre ML, "
            "Shopee e loja própria), alertas e comparação de fornecedores. Use os termos técnicos sem explicar o "
            "básico. Traga a decisão, o número que a sustenta e o risco principal; compare alternativas quando houver."
        ),
    },
    "profissional": {
        "nome": "Profissional",
        "promessa": "previsão, capital de giro e negociação com números na mesa",
        "instrucao": (
            "PERFIL DO USUÁRIO: PROFISSIONAL. Trate como gestor de compras: previsão de demanda e sua confiança, "
            "impacto no capital de giro e no ciclo de caixa, cenários (conservador/base/otimista quando houver), "
            "argumentos de negociação com o fornecedor e KPIs de operação (ruptura, giro, cobertura, nível de "
            "serviço). Estruture em decisão, cenários, riscos e KPIs a acompanhar."
        ),
    },
    "expert": {
        "nome": "Expert",
        "promessa": "a conta exposta, premissas na mesa, sem enrolação",
        "instrucao": (
            "PERFIL DO USUÁRIO: EXPERT. Resposta enxuta: primeiro a decisão em uma linha, depois os números e as "
            "premissas em lista ou tabela curta, depois a sensibilidade (o que muda a decisão) ou uma simulação. "
            "Sem explicações didáticas e sem frases de cortesia. Indique quais parâmetros ele pode customizar e "
            "integrações relevantes quando fizer sentido."
        ),
    },
}

# Onboarding: 4 perguntas; cada resposta vale pontos de 0 (iniciante) a 4 (expert).
PERGUNTAS = {
    "faturamento_mensal": {
        "texto": "Quanto a loja fatura por mês?",
        "opcoes": {"ate_10k": 0, "10k_50k": 1, "50k_200k": 2, "200k_1m": 3, "acima_1m": 4},
    },
    "skus": {
        "texto": "Quantos produtos (SKUs) ativos você tem?",
        "opcoes": {"ate_20": 0, "21_100": 1, "101_300": 2, "301_1000": 3, "acima_1000": 4},
    },
    "usa_planilha": {
        "texto": "Como você controla compras e estoque hoje?",
        "opcoes": {"nao": 0, "anotacoes": 1, "planilha": 2, "erp": 3, "bi": 4},
    },
    "conhece_indicadores": {
        "texto": "Quais indicadores você acompanha (cobertura, giro, ponto de pedido, margem por canal, ACOS)?",
        "opcoes": {"nao": 0, "alguns": 1, "essenciais": 2, "maioria": 3, "todos": 4},
    },
}
_ORDEM = ("iniciante", "intermediario", "avancado", "profissional", "expert")


def validar(perfil: str | None) -> str | None:
    perfil = (perfil or "").strip().lower().replace("á", "a").replace("ç", "c")
    return perfil if perfil in PERFIS else None


def sugerir_perfil(respostas: dict) -> dict:
    """Média dos pontos das respostas (0–4) arredondada vira o perfil."""
    if not isinstance(respostas, dict):
        raise ValueError("Envie as respostas do onboarding.")
    pontos = []
    for chave, pergunta in PERGUNTAS.items():
        valor = respostas.get(chave)
        if valor is None:
            continue
        if valor not in pergunta["opcoes"]:
            raise ValueError(f"Resposta inválida para '{chave}'.")
        pontos.append(pergunta["opcoes"][valor])
    if not pontos:
        raise ValueError("Responda ao menos uma pergunta.")
    media = sum(pontos) / len(pontos)
    perfil = _ORDEM[min(4, int(media + 0.5))]
    return {
        "perfil_sugerido": perfil,
        "nome": PERFIS[perfil]["nome"],
        "pontuacao_media": round(media, 2),
        "respondidas": len(pontos),
    }


def ler(tenant_id: str) -> str:
    salvo = dados_empresa.ler(tenant_id, CHAVE)
    return validar((salvo or {}).get("perfil") if isinstance(salvo, dict) else None) or PADRAO


def salvar(tenant_id: str, perfil: str) -> str:
    valido = validar(perfil)
    if not valido:
        raise ValueError(f"Perfil inválido. Use um destes: {', '.join(PERFIS)}.")
    dados_empresa.gravar(tenant_id, CHAVE, {"perfil": valido})
    return valido


def instrucao(perfil: str | None) -> str:
    return PERFIS[validar(perfil) or PADRAO]["instrucao"]


def como_lista() -> list[dict]:
    return [{"id": k, "nome": v["nome"], "promessa": v["promessa"]} for k, v in PERFIS.items()]
