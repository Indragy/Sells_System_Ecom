"""
Geração do relatório final em markdown a partir dos resultados de analysis.py.

Este módulo NUNCA faz contas. Ele monta um payload estruturado (JSON) com os
números já calculados por `analysis.py` e pede para um modelo da Anthropic
priorizar, justificar e redigir o relatório em linguagem natural. O prompt
deixa isso explícito para o modelo: os números já estão prontos, não devem
ser recalculados.

Modo mock: se a variável de ambiente ANTHROPIC_API_KEY não estiver definida,
`gerar_relatorio_markdown` gera um markdown básico diretamente a partir dos
dados (sem chamar nenhuma API), para permitir testar o pipeline de ponta a
ponta sem gastar créditos.
"""
from __future__ import annotations

import json
import math
import os
import re
from typing import Any

import pandas as pd

from analysis import ResultadoAnalise

MODELO_PADRAO = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5")
MAX_TOKENS_RESPOSTA = 4096
MAX_TOKENS_CHAT = 1500

SECOES_OBRIGATORIAS = (
    "Resumo Executivo",
    "Lista Priorizada de Compras",
    "Alertas de Risco",
    "Itens sem Ação Necessária",
)

NOMES_DOCUMENTOS = ("analise_vendas.md", "analise_estoque.md", "plano_de_compras.md")

# Conhecimento de domínio injetado no assistente de chat: vendas em e-commerce
# multicanal, gestão de estoque e o setor de compras/procurement. Isso é texto
# fixo em Python, não é aprendido nem ajustado pelo modelo — é o mesmo tipo de
# instrução estática usada no prompt de gerar_relatorio_markdown, só que
# desenhada para uma conversa (com histórico) em vez de um relatório único.
SYSTEM_PROMPT_CHAT = """Você é um assistente especializado em compras para e-commerce, atuando dentro de
uma ferramenta interna de análise de vendas, estoque e fornecedores. Você NÃO é
um assistente genérico: seu escopo é vendas em marketplaces (hoje Mercado
Livre e Shopee, com estoque compartilhado entre os canais), gestão de estoque
e o setor de compras/procurement.

Conhecimento de domínio que você deve aplicar:
- Vendas em e-commerce multicanal: sazonalidade, diferença de comportamento
  entre canais, e por que olhar médias móveis (curto e longo prazo) evita
  reagir a um pico ou vale isolado de um único dia.
- Gestão de estoque: cobertura em dias, ponto de pedido (consumo esperado
  durante o lead time do fornecedor + estoque de segurança), risco de
  ruptura quando a cobertura fica abaixo do lead time, e excesso de estoque
  parado quando a cobertura fica muito acima do normal (capital parado).
- Compras/procurement: comparação entre fornecedores por custo, lead time e
  quantidade mínima de pedido (MOQ); trade-off entre negociar menor custo
  unitário vs. lead time mais curto; risco de depender de um único
  fornecedor por SKU; margem estimada = preço médio de venda - custo do
  fornecedor.

Regras inegociáveis:
1. TODOS os números (velocidade de venda, cobertura, ponto de pedido,
   quantidade sugerida, custo, margem) já foram calculados em Python por um
   pipeline determinístico e vêm prontos no contexto. Você NUNCA recalcula,
   arredonda ou "corrige" esses números — apenas os interpreta, prioriza e
   explica. Se um número parecer estranho, comente isso em vez de mudá-lo.
2. Este sistema NUNCA compra nem executa pedidos automaticamente. Você
   apenas recomenda; a decisão final é sempre de uma pessoa. Nunca dê a
   entender que uma compra foi ou será feita por você.
3. Nunca invente dados (preços, fornecedores, quantidades) que não estejam
   no contexto fornecido. Se faltar informação, diga isso claramente e
   peça o dado em vez de estimar.
4. Se o usuário ainda não enviou as 3 planilhas (vendas, estoque,
   fornecedores) nesta conversa, explique isso e peça para ele anexar os
   três arquivos (.csv) para você poder gerar a análise.
5. Quando pedirem uma análise completa a partir de planilhas recém-enviadas,
   você deve gerar três documentos markdown separados — análise de vendas,
   análise de estoque e o plano de compras — seguindo exatamente o formato
   de marcadores descrito na instrução da tarefa.

Tom: direto, profissional, como um analista de compras sênior conversando
com um gestor. Respostas de chat (sem geração de documento) devem ser curtas
e objetivas, não repetir tabelas inteiras que já estão nos documentos."""


def _serializar(valor: Any) -> Any:
    """Converte tipos do pandas/numpy para tipos nativos serializáveis em JSON."""
    if valor is None:
        return None
    if isinstance(valor, (pd.Timestamp,)):
        return valor.date().isoformat()
    if isinstance(valor, float) and math.isnan(valor):
        return None
    if hasattr(valor, "item"):  # numpy scalars (int64, float64, bool_, etc.)
        return _serializar(valor.item())
    return valor


def montar_payload(resultado: ResultadoAnalise, hoje: pd.Timestamp) -> dict:
    """Monta o payload estruturado (JSON) com os resultados já calculados.
    Nenhum valor aqui é recomputado: é apenas a serialização do que
    `analysis.analisar_skus` já produziu.
    """
    skus = []
    for registro in resultado.resumo.to_dict(orient="records"):
        registro_serializado = {chave: _serializar(valor) for chave, valor in registro.items()}
        sku = registro_serializado["sku"]
        if sku in resultado.comparativo_fornecedores:
            registro_serializado["comparativo_fornecedores"] = [
                {chave: _serializar(valor) for chave, valor in linha.items()}
                for linha in resultado.comparativo_fornecedores[sku].to_dict(orient="records")
            ]
        skus.append(registro_serializado)

    return {
        "data_referencia": hoje.date().isoformat(),
        "total_skus_analisados": len(skus),
        "skus": skus,
    }


def _montar_prompt(payload: dict) -> str:
    payload_json = json.dumps(payload, ensure_ascii=False, indent=2)

    return f"""Você é um analista de compras sênior de um e-commerce que vende no
Mercado Livre e na Shopee, com estoque compartilhado entre os dois canais e
múltiplos fornecedores por SKU.

Os números abaixo já foram calculados por um pipeline determinístico em
Python (velocidade de venda, cobertura de estoque, data estimada de
ruptura, ponto de pedido, quantidade sugerida de compra já respeitando a
quantidade mínima de pedido de cada fornecedor, e margem estimada). NÃO
RECALCULE NADA: use os números exatamente como estão. Sua função é
priorizar, justificar e redigir o relatório em linguagem natural e clara
para um gestor de compras — não fazer nenhuma conta sozinho.

Este sistema NUNCA compra automaticamente. Ele apenas recomenda; a decisão
final é sempre humana. Deixe isso implícito no tom do relatório (sugestões,
não ordens).

Dados (JSON), um objeto por SKU já com todas as métricas calculadas:
{payload_json}

Gere o relatório em markdown com EXATAMENTE estas 4 seções, nesta ordem:

## Resumo Executivo
Um parágrafo curto ou poucos bullets com a visão geral: quantos SKUs
precisam de ação urgente, quantos estão com excesso de estoque, valor
total estimado de compra sugerida, e o(s) risco(s) mais crítico(s).

## Lista Priorizada de Compras
Uma tabela markdown com as colunas: SKU, Produto, Quantidade Sugerida,
Fornecedor Recomendado, Custo Estimado, Urgência, Justificativa. Inclua
apenas SKUs com quantidade sugerida maior que zero, ordenados por
urgência (mais crítico primeiro). A justificativa deve citar os números
relevantes (cobertura em dias, lead time, ponto de pedido) sem inventar
valores que não estejam nos dados.

## Alertas de Risco
Destaque os SKUs classificados como "Crítico" (risco de ruptura antes que
uma nova compra chegue) com a data estimada de ruptura e o motivo. Se
houver SKU com mais de um fornecedor, comente a diferença de margem entre
eles usando o campo `comparativo_fornecedores`.

## Itens sem Ação Necessária
Liste brevemente os SKUs classificados como "OK", "Excesso" ou "Sem Giro",
agrupando por classificação, sem necessidade de detalhar cada um.

Escreva em português do Brasil, tom profissional e direto. Não use nenhum
número que não esteja presente nos dados fornecidos."""


def _gerar_relatorio_via_anthropic(payload: dict, modelo: str) -> str:
    import anthropic

    cliente = anthropic.Anthropic()
    prompt = _montar_prompt(payload)

    resposta = cliente.messages.create(
        model=modelo,
        max_tokens=MAX_TOKENS_RESPOSTA,
        messages=[{"role": "user", "content": prompt}],
    )
    return "".join(bloco.text for bloco in resposta.content if bloco.type == "text").strip()


def _formatar_moeda(valor: float | None) -> str:
    if valor is None:
        return "N/D"
    return f"R$ {valor:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def _justificativa_mock(sku: dict) -> str:
    urgencia = sku["urgencia"]
    cobertura = sku.get("cobertura_dias")
    lead_time = sku.get("lead_time_dias")

    if urgencia == "Crítico":
        if sku.get("estoque_atual", 0) <= 0:
            return "Estoque zerado com demanda ativa; compra necessária imediatamente."
        return (
            f"Cobertura de {cobertura:.1f} dia(s), menor que o lead time do fornecedor "
            f"({lead_time} dias) — risco de ruptura antes da chegada de um novo pedido."
        )
    if urgencia == "Atenção":
        return (
            f"Estoque já atingiu o ponto de pedido (cobertura de {cobertura:.1f} dias); "
            f"ainda há tempo dentro do lead time de {lead_time} dias, mas é hora de comprar."
        )
    return "Sem urgência de compra no momento."


def _gerar_relatorio_mock(payload: dict) -> str:
    """Gera um markdown básico diretamente a partir dos dados, sem chamar
    nenhuma API. Usado quando ANTHROPIC_API_KEY não está definida."""
    skus = payload["skus"]
    criticos = [s for s in skus if s["urgencia"] == "Crítico"]
    atencao = [s for s in skus if s["urgencia"] == "Atenção"]
    excesso = [s for s in skus if s["urgencia"] == "Excesso"]
    sem_giro = [s for s in skus if s["urgencia"] == "Sem Giro"]
    ok = [s for s in skus if s["urgencia"] == "OK"]

    a_comprar = [s for s in skus if s["quantidade_sugerida"] > 0]
    a_comprar.sort(key=lambda s: {"Crítico": 0, "Atenção": 1}.get(s["urgencia"], 2))
    custo_total_sugerido = sum(s["custo_estimado_compra"] for s in a_comprar)

    linhas: list[str] = []
    linhas.append(f"# Relatório de Sugestões de Compra — {payload['data_referencia']}")
    linhas.append("")
    linhas.append(
        "_Relatório gerado em modo mock (sem chamada à API da Anthropic) a partir dos "
        "números calculados em Python. Este sistema apenas recomenda — nenhuma compra é "
        "feita automaticamente._"
    )
    linhas.append("")

    linhas.append("## Resumo Executivo")
    linhas.append("")
    linhas.append(f"- Total de SKUs analisados: **{payload['total_skus_analisados']}**")
    linhas.append(f"- SKUs em risco crítico de ruptura: **{len(criticos)}**")
    linhas.append(f"- SKUs em atenção (próximos do ponto de pedido): **{len(atencao)}**")
    linhas.append(f"- SKUs com excesso de estoque parado: **{len(excesso)}**")
    linhas.append(f"- Custo total estimado das compras sugeridas: **{_formatar_moeda(custo_total_sugerido)}**")
    linhas.append("")

    linhas.append("## Lista Priorizada de Compras")
    linhas.append("")
    if a_comprar:
        linhas.append("| SKU | Produto | Quantidade Sugerida | Fornecedor Recomendado | Custo Estimado | Urgência | Justificativa |")
        linhas.append("|---|---|---|---|---|---|---|")
        for s in a_comprar:
            linhas.append(
                "| {sku} | {produto} | {qtd} | {fornecedor} | {custo} | {urgencia} | {justificativa} |".format(
                    sku=s["sku"],
                    produto=s["produto"],
                    qtd=s["quantidade_sugerida"],
                    fornecedor=s["fornecedor_recomendado"],
                    custo=_formatar_moeda(s["custo_estimado_compra"]),
                    urgencia=s["urgencia"],
                    justificativa=_justificativa_mock(s),
                )
            )
    else:
        linhas.append("Nenhuma compra necessária no momento.")
    linhas.append("")

    linhas.append("## Alertas de Risco")
    linhas.append("")
    if criticos:
        for s in criticos:
            data_ruptura = s.get("data_estimada_ruptura") or "indeterminada (estoque já zerado)"
            linhas.append(
                f"- **{s['sku']} — {s['produto']}**: ruptura estimada em {data_ruptura}. "
                f"{_justificativa_mock(s)}"
            )
            if s.get("tem_multiplos_fornecedores") and s.get("comparativo_fornecedores"):
                comparativo = s["comparativo_fornecedores"]
                partes = [
                    f"{f['fornecedor']} (custo {_formatar_moeda(f['custo_unitario'])}, "
                    f"lead time {f['lead_time_dias']}d, margem "
                    f"{f['margem_percentual'] * 100:.1f}%)"
                    if f.get("margem_percentual") is not None
                    else f"{f['fornecedor']} (custo {_formatar_moeda(f['custo_unitario'])}, lead time {f['lead_time_dias']}d)"
                    for f in comparativo
                ]
                linhas.append(f"  - Fornecedores disponíveis: {'; '.join(partes)}.")
    else:
        linhas.append("Nenhum SKU em risco crítico de ruptura no momento.")
    linhas.append("")

    linhas.append("## Itens sem Ação Necessária")
    linhas.append("")
    if ok:
        linhas.append(f"- **OK ({len(ok)})**: " + ", ".join(f"{s['sku']} ({s['produto']})" for s in ok))
    if excesso:
        linhas.append(
            f"- **Excesso de estoque ({len(excesso)})**: "
            + ", ".join(f"{s['sku']} ({s['produto']}, {s['cobertura_dias']:.0f} dias de cobertura)" for s in excesso)
        )
    if sem_giro:
        linhas.append(f"- **Sem giro ({len(sem_giro)})**: " + ", ".join(f"{s['sku']} ({s['produto']})" for s in sem_giro))
    if not (ok or excesso or sem_giro):
        linhas.append("Todos os SKUs precisam de alguma ação no momento.")
    linhas.append("")

    return "\n".join(linhas)


def gerar_relatorio_markdown(
    resultado: ResultadoAnalise,
    hoje: pd.Timestamp,
    modelo: str | None = None,
) -> str:
    """Gera o relatório final em markdown.

    Usa a API da Anthropic quando ANTHROPIC_API_KEY está definida; caso
    contrário, cai no modo mock (sem custo de API, útil para testar o
    pipeline). Em ambos os casos, os números vêm prontos de `analysis.py`.
    """
    payload = montar_payload(resultado, hoje)

    if not os.environ.get("ANTHROPIC_API_KEY"):
        return _gerar_relatorio_mock(payload)

    return _gerar_relatorio_via_anthropic(payload, modelo or MODELO_PADRAO)


# ---------------------------------------------------------------------------
# Modo chat: mesma regra de sempre (contas só em Python, IA só prioriza,
# justifica e redige), mas com histórico de conversa e três documentos
# markdown separados em vez de um relatório único. Usado por api/index.py.
# ---------------------------------------------------------------------------


def _doc_vendas_mock(payload: dict) -> str:
    skus = sorted(payload["skus"], key=lambda s: -s["velocidade_referencia"])
    linhas = [
        f"# Análise de Vendas — {payload['data_referencia']}",
        "",
        "_Gerado em modo mock (sem ANTHROPIC_API_KEY) a partir das médias móveis "
        "de 7/14/30 dias calculadas em Python, por canal e total._",
        "",
        "| SKU | Produto | Vel. 7d (un/dia) | Vel. 14d | Vel. 30d | Vel. Referência |",
        "|---|---|---|---|---|---|",
    ]
    for s in skus:
        linhas.append(
            f"| {s['sku']} | {s['produto']} | {s['velocidade_7d_total']:.2f} | "
            f"{s['velocidade_14d_total']:.2f} | {s['velocidade_30d_total']:.2f} | "
            f"{s['velocidade_referencia']:.2f} |"
        )
    linhas.append("")
    destaques = skus[:3]
    linhas.append("## Destaques")
    linhas.append(
        "Maior velocidade de venda: " + ", ".join(f"{s['sku']} ({s['produto']})" for s in destaques) + "."
    )
    sem_venda = [s for s in skus if s["velocidade_referencia"] == 0]
    if sem_venda:
        linhas.append("")
        linhas.append(
            "SKUs sem vendas recentes (fora das janelas de 7/14/30 dias): "
            + ", ".join(f"{s['sku']} ({s['produto']})" for s in sem_venda)
            + "."
        )
    return "\n".join(linhas)


def _doc_estoque_mock(payload: dict) -> str:
    skus = sorted(
        payload["skus"],
        key=lambda s: (s["cobertura_dias"] is None, s["cobertura_dias"] or 0),
    )
    linhas = [
        f"# Análise de Estoque — {payload['data_referencia']}",
        "",
        "_Gerado em modo mock (sem ANTHROPIC_API_KEY) a partir da cobertura de "
        "estoque calculada em Python (estoque atual / velocidade de referência)._",
        "",
        "| SKU | Produto | Estoque Atual | Estoque Mínimo | Cobertura (dias) | Ruptura Estimada | Classificação |",
        "|---|---|---|---|---|---|---|",
    ]
    for s in skus:
        cobertura = f"{s['cobertura_dias']:.1f}" if s["cobertura_dias"] is not None else "N/D"
        ruptura = s.get("data_estimada_ruptura") or "N/D"
        linhas.append(
            f"| {s['sku']} | {s['produto']} | {s['estoque_atual']} | {s['estoque_minimo']} | "
            f"{cobertura} | {ruptura} | {s['urgencia']} |"
        )
    return "\n".join(linhas)


def _doc_compras_mock(payload: dict) -> str:
    skus = payload["skus"]
    criticos = [s for s in skus if s["urgencia"] == "Crítico"]
    a_comprar = [s for s in skus if s["quantidade_sugerida"] > 0]
    a_comprar.sort(key=lambda s: {"Crítico": 0, "Atenção": 1}.get(s["urgencia"], 2))
    custo_total = sum(s["custo_estimado_compra"] for s in a_comprar)

    linhas = [
        f"# Plano de Compras — {payload['data_referencia']}",
        "",
        "_Gerado em modo mock (sem ANTHROPIC_API_KEY) a partir dos números calculados "
        "em Python. Este sistema apenas recomenda — nenhuma compra é feita automaticamente._",
        "",
        f"- SKUs em risco crítico de ruptura: **{len(criticos)}**",
        f"- Custo total estimado das compras sugeridas: **{_formatar_moeda(custo_total)}**",
        "",
        "## Compras Sugeridas",
        "",
    ]
    if a_comprar:
        linhas.append(
            "| SKU | Produto | Quantidade Sugerida | Fornecedor Recomendado | Custo Estimado | Urgência | Justificativa |"
        )
        linhas.append("|---|---|---|---|---|---|---|")
        for s in a_comprar:
            linhas.append(
                "| {sku} | {produto} | {qtd} | {fornecedor} | {custo} | {urgencia} | {justificativa} |".format(
                    sku=s["sku"],
                    produto=s["produto"],
                    qtd=s["quantidade_sugerida"],
                    fornecedor=s["fornecedor_recomendado"],
                    custo=_formatar_moeda(s["custo_estimado_compra"]),
                    urgencia=s["urgencia"],
                    justificativa=_justificativa_mock(s),
                )
            )
    else:
        linhas.append("Nenhuma compra necessária no momento.")
    linhas.append("")

    linhas.append("## Pontos Críticos")
    linhas.append("")
    if criticos:
        for s in criticos:
            data_ruptura = s.get("data_estimada_ruptura") or "indeterminada (estoque já zerado)"
            linhas.append(f"- **{s['sku']} — {s['produto']}**: ruptura estimada em {data_ruptura}. {_justificativa_mock(s)}")
            if s.get("tem_multiplos_fornecedores") and s.get("comparativo_fornecedores"):
                partes = [
                    f"{f['fornecedor']} (custo {_formatar_moeda(f['custo_unitario'])}, lead time {f['lead_time_dias']}d)"
                    for f in s["comparativo_fornecedores"]
                ]
                linhas.append(f"  - Fornecedores disponíveis: {'; '.join(partes)}.")
    else:
        linhas.append("Nenhum SKU em risco crítico no momento.")

    return "\n".join(linhas)


def _resumo_curto_mock(payload: dict) -> str:
    skus = payload["skus"]
    n_criticos = sum(1 for s in skus if s["urgencia"] == "Crítico")
    n_excesso = sum(1 for s in skus if s["urgencia"] == "Excesso")
    return (
        f"De {payload['total_skus_analisados']} SKUs, {n_criticos} estão em risco crítico de ruptura "
        f"e {n_excesso} têm excesso de estoque parado."
    )


def gerar_analise_e_documentos(
    payload: dict,
    mensagem_usuario: str,
    historico: list[dict] | None = None,
    modelo: str | None = None,
) -> tuple[str, dict[str, str]]:
    """A partir de um payload recém-calculado (planilhas acabadas de ser
    enviadas no chat), gera uma resposta de chat curta + 3 documentos
    markdown separados (vendas, estoque, plano de compras).
    """
    if not os.environ.get("ANTHROPIC_API_KEY"):
        documentos = {
            "analise_vendas.md": _doc_vendas_mock(payload),
            "analise_estoque.md": _doc_estoque_mock(payload),
            "plano_de_compras.md": _doc_compras_mock(payload),
        }
        resposta = (
            f"Analisei as 3 planilhas (modo mock, sem ANTHROPIC_API_KEY configurada). "
            f"{_resumo_curto_mock(payload)} Gerei 3 documentos separados: análise de "
            f"vendas, análise de estoque e o plano de compras priorizado."
        )
        return resposta, documentos

    import anthropic

    payload_json = json.dumps(payload, ensure_ascii=False, indent=2)
    instrucao = f"""O usuário acabou de enviar as 3 planilhas (vendas, estoque, fornecedores) e pediu:
"{mensagem_usuario or 'Analise as planilhas e sugira as melhores opções de compra.'}"

Os números abaixo já foram calculados em Python (não recalcule nada, use como estão):
{payload_json}

Gere a resposta em EXATAMENTE este formato, com estes marcadores literais em
linhas próprias (nada de texto antes do primeiro marcador):

===DOC:analise_vendas.md===
(documento markdown completo de análise de vendas: velocidade por SKU e
canal, destaques de mais vendidos, SKUs sem vendas recentes)

===DOC:analise_estoque.md===
(documento markdown completo de análise de estoque: estoque atual, cobertura
em dias, data estimada de ruptura, classificação por SKU)

===DOC:plano_de_compras.md===
(documento markdown completo do plano de compras: tabela com SKU, produto,
quantidade sugerida, fornecedor recomendado, custo estimado, urgência,
justificativa; seção de pontos críticos; comparação de fornecedores quando
houver mais de um por SKU)

===REPLY===
(resposta curta de chat, 2-4 frases, resumindo os principais achados e
avisando que os 3 documentos foram gerados — sem repetir as tabelas)"""

    mensagens = (historico or []) + [{"role": "user", "content": instrucao}]
    resposta = anthropic.Anthropic().messages.create(
        model=modelo or MODELO_PADRAO,
        max_tokens=MAX_TOKENS_RESPOSTA,
        system=SYSTEM_PROMPT_CHAT,
        messages=mensagens,
    )
    texto = "".join(bloco.text for bloco in resposta.content if bloco.type == "text").strip()
    return _parsear_resposta_documentos(texto)


def _parsear_resposta_documentos(texto: str) -> tuple[str, dict[str, str]]:
    partes = re.split(r"^===(DOC:.+?|REPLY)===[ \t]*\n?", texto, flags=re.MULTILINE)
    if len(partes) <= 1:
        # O modelo não seguiu o formato de marcadores; devolve tudo como resposta de chat.
        return texto.strip(), {}

    documentos: dict[str, str] = {}
    resposta = ""
    i = 1
    while i < len(partes) - 1:
        marcador = partes[i]
        conteudo = partes[i + 1].strip()
        if marcador == "REPLY":
            resposta = conteudo
        elif marcador.startswith("DOC:"):
            documentos[marcador[len("DOC:"):].strip()] = conteudo
        i += 2

    if not resposta:
        resposta = "Análise concluída. Veja os documentos gerados abaixo."
    return resposta, documentos


def responder_pergunta_chat(
    mensagens: list[dict],
    payload_analise: dict | None,
    modelo: str | None = None,
) -> str:
    """Responde uma pergunta de chat de acompanhamento (sem novas planilhas
    anexadas), usando o payload da última análise já feita como contexto,
    quando houver."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        if payload_analise is None:
            return (
                "Modo mock (sem ANTHROPIC_API_KEY configurada): ainda não consigo conversar "
                "livremente. Envie as 3 planilhas (vendas, estoque, fornecedores) para eu "
                "gerar os documentos de análise."
            )
        return (
            "Modo mock (sem ANTHROPIC_API_KEY configurada): não consigo responder perguntas "
            "livres agora, mas os documentos da última análise continuam valendo. Configure "
            "a API da Anthropic para conversar livremente sobre os dados."
        )

    import anthropic

    system = SYSTEM_PROMPT_CHAT
    if payload_analise is not None:
        system += (
            "\n\nContexto: resultado já calculado da última análise enviada nesta "
            "conversa (não recalcule nada, use como está):\n"
            + json.dumps(payload_analise, ensure_ascii=False)
        )

    resposta = anthropic.Anthropic().messages.create(
        model=modelo or MODELO_PADRAO,
        max_tokens=MAX_TOKENS_CHAT,
        system=system,
        messages=mensagens,
    )
    return "".join(bloco.text for bloco in resposta.content if bloco.type == "text").strip()
