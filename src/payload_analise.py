"""Pacote de dados (payload) que vai para a IA e para os documentos: só
serializa o que `analysis.py` calculou e aplica os ajustes pedidos no chat
(teto de orçamento, promoção planejada) usando as MESMAS funções de cálculo
de `analysis.py`. Nenhuma fórmula nova vive aqui."""

from __future__ import annotations

import copy
import math
import os
import re
from typing import Any

import pandas as pd

from analysis import (
    HORIZONTE_COBERTURA_ALVO_DIAS,
    ResultadoAnalise,
    calcular_cobertura,
    calcular_data_ruptura,
    classificar_saude_compra,
    decidir_compra,
)
from ia_prompts import (  # noqa: F401
    FERRAMENTAS_CHAT,
)

DIAS_DADOS_VELHOS_PADRAO = 7  # acima disso o relatório avisa que os dados estão velhos


def _serializar(valor: Any) -> Any:
    """Converte tipos do pandas/numpy para tipos nativos serializáveis em JSON."""
    if valor is None or valor is pd.NaT:
        return None
    if isinstance(valor, (dict, list, tuple)):
        return valor
    try:
        if pd.isna(valor):  # NaT, NaN, pd.NA — produto sem venda não tem data de ruptura
            return None
    except (TypeError, ValueError):
        pass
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

    financeiro_serializado = {chave: _serializar(valor) for chave, valor in resultado.financeiro.items()}

    # Data dos dados (item 8 da auditoria): a da venda mais recente recebida,
    # nunca a data de hoje — um relatório com "referência: hoje" sobre
    # planilha de 2 meses atrás passa por atual. `hoje` é a data real em que o
    # relatório é gerado, usada só para medir a idade dos dados.
    ultima_venda = getattr(resultado, "data_ultima_venda", None)
    alertas_dados: list[str] = []
    dias_desde_ultima_venda = None
    if ultima_venda is not None and not pd.isna(ultima_venda):
        data_referencia = pd.Timestamp(ultima_venda).date().isoformat()
        dias_desde_ultima_venda = max(int((hoje.normalize() - pd.Timestamp(ultima_venda).normalize()).days), 0)
        limite = int(os.environ.get("ALFRED_DIAS_DADOS_VELHOS", DIAS_DADOS_VELHOS_PADRAO))
        if dias_desde_ultima_venda > limite:
            alertas_dados.append(
                f"Dados desatualizados: a venda mais recente da planilha é de {data_referencia}, "
                f"{dias_desde_ultima_venda} dias atrás. Atualize vendas e estoque antes de fechar o pedido."
            )
    else:
        data_referencia = hoje.date().isoformat()
        alertas_dados.append("Sem vendas na planilha: não há data de referência dos dados.")

    return {
        "data_referencia": data_referencia,
        "data_geracao": hoje.date().isoformat(),
        "dias_desde_ultima_venda": dias_desde_ultima_venda,
        "alertas_dados": alertas_dados,
        "eventos_proximos": list(getattr(resultado, "eventos_proximos", []) or []),
        "total_skus_analisados": len(skus),
        "skus": skus,
        "financeiro": financeiro_serializado,
    }


def montar_payload_backtest(resultado, hoje: pd.Timestamp) -> dict:
    """Serializa um `backtest.ResultadoBacktest` para JSON — mesmo
    princípio de `montar_payload`: nenhum valor é recomputado aqui, só
    convertido para tipos nativos."""
    por_sku = [
        {chave: _serializar(valor) for chave, valor in registro.items()}
        for registro in resultado.por_sku.to_dict(orient="records")
    ]
    return {
        "data_referencia": hoje.date().isoformat(),
        "janela_dias": resultado.janela_dias,
        "r_evitado_ruptura_reais": resultado.r_evitado_ruptura_reais,
        "r_evitado_excesso_reais": resultado.r_evitado_excesso_reais,
        "dias_ruptura_evitados_total": resultado.dias_ruptura_evitados_total,
        "premissas": list(resultado.premissas),
        "por_sku": por_sku,
    }


def montar_payload_backtest_comparativo(resultado, hoje: pd.Timestamp) -> dict:
    """Serializa um `backtest.ResultadoBacktestComparativo` para JSON —
    mesmo princípio de `montar_payload`/`montar_payload_backtest`: nenhum
    valor é recomputado aqui, só convertido para tipos nativos."""
    por_sku = [
        {chave: _serializar(valor) for chave, valor in registro.items()}
        for registro in resultado.por_sku.to_dict(orient="records")
    ]
    por_categoria = [
        {chave: _serializar(valor) for chave, valor in registro.items()}
        for registro in resultado.por_categoria.to_dict(orient="records")
    ]
    totais = {chave: _serializar(valor) for chave, valor in resultado.totais.items()}
    return {
        "data_referencia": hoje.date().isoformat(),
        "janela_dias": resultado.janela_dias,
        "passo_dias": resultado.passo_dias,
        "metodo_vencedor": resultado.metodo_vencedor,
        "totais": totais,
        "por_categoria": por_categoria,
        "por_sku": por_sku,
        "premissas": list(resultado.premissas),
    }


# Heurística determinística (nunca a IA) para detectar um teto de orçamento
# ("no máximo 45% do faturamento") dito explicitamente pelo usuário na
# mensagem. Mesmo espírito de _detectar_periodo_mock: texto simples, sem
# chamar modelo nenhum — o número só é aceito se vier escrito pelo próprio
# usuário, nunca inventado ou "lembrado" por uma IA.
#
# A palavra-gatilho precisa estar BEM PERTO do percentual (poucos caracteres
# de distância, sem outro "%" ou dígito no meio) — não basta aparecer em
# qualquer lugar da mensagem. Sem isso, uma frase como "Qual o limite de
# peso que o fornecedor aceita? Hoje vendi com 20% de desconto" dispararia
# um corte de orçamento de 20% que o usuário nunca pediu, só porque "limite"
# e "20%" estavam na mesma mensagem, sem relação nenhuma entre si.
_PADRAO_TETO_ORCAMENTO = re.compile(
    r"(?:no\s+m[áa]ximo|m[áa]ximo\s+de|at[ée]|teto\s+de|limite\s+de"
    r"|n[ãa]o\s+(?:pode\s+|deve\s+)?(?:passar|passe|exceder|exceda|superar|supere)\s+(?:de\s+)?"
    r"|n[ãa]o\s+ultrapass\w*)"
    r"[^%\d]{0,20}(\d{1,3}(?:[.,]\d+)?)\s*%",
    re.IGNORECASE,
)


def detectar_teto_orcamento_percentual(mensagem: str) -> float | None:
    """Procura um percentual de teto de orçamento na mensagem do usuário
    (ex.: "a compra deve afetar NO MÁXIMO 45% do meu faturamento"). Só
    retorna um valor quando a palavra-gatilho de limite vem bem próxima de
    um número seguido de "%" — evita confundir com qualquer outra menção
    solta a percentual em outra parte da mensagem (ex.: "qual o limite de
    peso... vendi com 20% de desconto")."""
    match = _PADRAO_TETO_ORCAMENTO.search(mensagem or "")
    if not match:
        return None
    valor = float(match.group(1).replace(",", "."))
    return valor if 0 < valor <= 100 else None


def aplicar_teto_orcamento(payload: dict, teto_percentual: float) -> dict:
    """Ajusta o plano de compras (payload já calculado por analysis.py) para
    caber num teto de % do faturamento projetado, informado pelo usuário.

    Nunca reduz a quantidade de um SKU pela metade: os SKUs já vêm
    ordenados por urgência (Crítico primeiro), e este corte é sempre por
    SKU inteiro, do menos urgente para o mais urgente, até caber no teto —
    financiar parcialmente a reposição de um item crítico não faz sentido
    prático. Um SKU cortado fica com `quantidade_sugerida` zerada PARA ESTE
    PLANO, mas a necessidade real nunca desaparece: fica guardada em
    `quantidade_necessaria_original`/`custo_necessario_original`, e o
    motivo (`dentro_do_orcamento: False`) fica explícito em cada SKU — para
    os documentos e o painel sempre mostrarem a mesma coisa que a resposta
    do chat descreve."""
    payload = copy.deepcopy(payload)
    financeiro = dict(payload.get("financeiro") or {})
    faturamento_projetado = financeiro.get("faturamento_projetado_horizonte") or 0.0

    if faturamento_projetado <= 0:
        financeiro["teto_orcamento_percentual"] = teto_percentual
        financeiro["teto_orcamento_aviso"] = (
            "Não há faturamento projetado suficiente no período para aplicar esse "
            "teto — o plano de compras segue sem ajuste."
        )
        payload["financeiro"] = financeiro
        return payload

    orcamento_maximo = faturamento_projetado * (teto_percentual / 100)
    skus = payload.get("skus") or []

    # Idempotência: se um teto já foi aplicado antes nesta mesma conversa (o
    # usuário pede um teto diferente sem reenviar as planilhas — o payload
    # chega de volta já ajustado via analysis_context), restaura a
    # necessidade real de cada SKU antes de aplicar o novo teto. Sem isso,
    # um SKU adiado na primeira rodada fica com quantidade_sugerida=0 pra
    # sempre, e a segunda chamada o trata como "sem necessidade de compra"
    # em vez de reavaliá-lo contra o novo limite.
    for sku in skus:
        if sku.get("dentro_do_orcamento") is False:
            if "quantidade_necessaria_original" in sku:
                sku["quantidade_sugerida"] = sku["quantidade_necessaria_original"]
            if "custo_necessario_original" in sku:
                sku["custo_estimado_compra"] = sku["custo_necessario_original"]
            if "custo_mensalizado_necessario_original" in sku:
                sku["custo_mensalizado_compra"] = sku["custo_mensalizado_necessario_original"]

    # Totais "antes do teto" recalculados a partir da necessidade já
    # restaurada acima — nunca confiando em financeiro.custo_*_sugeridas,
    # que pode já estar pós-corte de uma aplicação anterior.
    custo_total_sem_teto = 0.0
    custo_mensalizado_sem_teto = 0.0
    for sku in skus:
        if (sku.get("quantidade_sugerida") or 0) > 0:
            custo_total_sem_teto += sku.get("custo_estimado_compra") or 0.0
            custo_mensalizado_sem_teto += sku.get("custo_mensalizado_compra") or sku.get("custo_estimado_compra") or 0.0

    acumulado_mensalizado = 0.0
    acumulado_bruto = 0.0
    n_adiados = 0
    valor_adiado = 0.0
    orcamento_estourado = False  # uma vez estourado, tudo que vem depois (menos
    # urgente, pela ordenação já existente) também fica de fora — nunca deixa um
    # SKU de prioridade menor "furar a fila" só porque é mais barato que um mais
    # urgente que não coube.

    for sku in skus:
        quantidade = sku.get("quantidade_sugerida") or 0
        if quantidade <= 0:
            sku["dentro_do_orcamento"] = True
            continue

        custo_bruto = sku.get("custo_estimado_compra") or 0.0
        custo_mensalizado = sku.get("custo_mensalizado_compra")
        if custo_mensalizado is None:
            custo_mensalizado = custo_bruto

        if not orcamento_estourado and acumulado_mensalizado + custo_mensalizado <= orcamento_maximo:
            sku["dentro_do_orcamento"] = True
            acumulado_mensalizado += custo_mensalizado
            acumulado_bruto += custo_bruto
        else:
            orcamento_estourado = True
            sku["dentro_do_orcamento"] = False
            sku["quantidade_necessaria_original"] = quantidade
            sku["custo_necessario_original"] = custo_bruto
            sku["custo_mensalizado_necessario_original"] = custo_mensalizado
            sku["quantidade_sugerida"] = 0
            sku["custo_estimado_compra"] = 0.0
            sku["custo_mensalizado_compra"] = 0.0
            n_adiados += 1
            valor_adiado += custo_bruto

    financeiro["teto_orcamento_percentual"] = teto_percentual
    financeiro["orcamento_maximo_horizonte"] = orcamento_maximo
    financeiro["n_skus_adiados_por_orcamento"] = n_adiados
    financeiro["valor_adiado_por_orcamento"] = valor_adiado
    financeiro["custo_total_compras_sugeridas_antes_do_teto"] = custo_total_sem_teto
    financeiro["custo_mensalizado_compras_sugeridas_antes_do_teto"] = custo_mensalizado_sem_teto
    financeiro["percentual_faturamento_comprometido_antes_do_teto"] = (
        (custo_mensalizado_sem_teto / faturamento_projetado * 100) if faturamento_projetado > 0 else None
    )

    financeiro["custo_total_compras_sugeridas"] = acumulado_bruto
    financeiro["custo_mensalizado_compras_sugeridas"] = acumulado_mensalizado
    financeiro["saldo_projetado_apos_compras"] = faturamento_projetado - acumulado_mensalizado
    percentual = (acumulado_mensalizado / faturamento_projetado * 100) if faturamento_projetado > 0 else None
    financeiro["percentual_faturamento_comprometido"] = percentual
    financeiro["classificacao_saude_compra"] = classificar_saude_compra(percentual)

    payload["financeiro"] = financeiro
    return payload


def _recalcular_campos_dependentes_de_velocidade(sku: dict, hoje: pd.Timestamp) -> None:
    """Após mudar `velocidade_referencia`/`previsao_demanda_diaria` de um SKU
    (ver `aplicar_promocao_planejada`), recalcula em cascata tudo que
    depende dela — mesmas fórmulas de `analysis.py` (nunca duplicadas aqui
    como conta nova), só que operando direto no dict já serializado em vez
    de reprocessar vendas/estoque/fornecedores do zero. Muta `sku` no lugar."""
    velocidade = sku["velocidade_referencia"]
    # Estoque que entra na conta (sem o Full que não atende os outros canais).
    dados_conta = (sku.get("rastreabilidade") or {}).get("dados") or {}
    estoque_atual = dados_conta.get("estoque_disponivel", sku["estoque_atual"])
    em_transito = int(sku.get("estoque_em_transito") or 0)
    posicao = estoque_atual + em_transito

    cobertura_dias = calcular_cobertura(estoque_atual, velocidade)
    cobertura_com_transito = calcular_cobertura(posicao, velocidade)
    data_ruptura = calcular_data_ruptura(hoje, cobertura_dias)
    chegada = pd.to_datetime(sku.get("data_chegada_transito"), errors="coerce")
    transito_chega_a_tempo = bool(
        em_transito > 0 and pd.notna(chegada) and (data_ruptura is None or chegada <= data_ruptura)
    )
    decisao = decidir_compra(
        velocidade_referencia=velocidade,
        media_30d=float(sku.get("media_30d") or 0.0),
        estoque_atual=estoque_atual,
        estoque_em_transito=em_transito,
        transito_chega_a_tempo=transito_chega_a_tempo,
        cobertura_dias=cobertura_dias,
        cobertura_com_transito=cobertura_com_transito,
        lead_time_dias=sku["lead_time_dias"],
        estoque_seguranca=sku["estoque_minimo"],
        origem_seguranca=sku.get("estoque_minimo_origem"),
        quantidade_minima_pedido=sku["quantidade_minima_pedido"],
        multiplo_caixa=int(sku.get("multiplo_caixa") or 1),
        custo_total_unitario=float(sku.get("custo_total_unitario") or sku["custo_unitario"]),
        fornecedor=sku.get("fornecedor_recomendado"),
        alerta_fornecedor=sku.get("alerta_fornecedor"),
        descartados=sku.get("fornecedores_descartados") or [],
        prazo_pagamento_dias=int(
            ((sku.get("rastreabilidade") or {}).get("dados") or {}).get("prazo_pagamento_dias") or 0
        ),
    )
    ponto_pedido = decisao.ponto_pedido
    quantidade_sugerida = decisao.quantidade_sugerida
    urgencia = decisao.urgencia
    custo_estimado_compra = decisao.custo_estimado_compra
    dias_cobertura_compra = decisao.dias_cobertura_compra
    custo_mensalizado_compra = decisao.custo_mensalizado_compra
    sku["cobertura_com_transito_dias"] = cobertura_com_transito
    sku["rastreabilidade"] = decisao.rastreabilidade

    sku["cobertura_dias"] = cobertura_dias
    sku["data_estimada_ruptura"] = _serializar(calcular_data_ruptura(hoje, cobertura_dias))
    sku["ponto_pedido"] = ponto_pedido
    sku["quantidade_sugerida"] = quantidade_sugerida
    sku["urgencia"] = urgencia
    sku["custo_estimado_compra"] = custo_estimado_compra
    sku["dias_cobertura_compra_sugerida"] = dias_cobertura_compra
    sku["custo_mensalizado_compra"] = custo_mensalizado_compra
    sku["valor_em_excesso_reais"] = sku.get("valor_em_estoque_reais", 0.0) if urgencia == "Excesso" else 0.0


def _recalcular_totais_financeiros_apos_ajuste(payload: dict) -> None:
    """Depois de `aplicar_promocao_planejada` mudar a quantidade sugerida de
    algum SKU, os totais em `financeiro` (que já vieram prontos de
    `analysis.calcular_indicadores_financeiros`) ficam desatualizados —
    recalcula só os campos que dependem de `quantidade_sugerida`/
    `custo_estimado_compra` (faturamento e capital imobilizado não mudam,
    ficam como estavam)."""
    skus = payload.get("skus") or []
    financeiro = dict(payload.get("financeiro") or {})
    faturamento_projetado = financeiro.get("faturamento_projetado_horizonte") or 0.0

    custo_total = 0.0
    custo_mensalizado = 0.0
    capital_em_excesso = 0.0
    for sku in skus:
        if (sku.get("quantidade_sugerida") or 0) > 0:
            custo_total += sku.get("custo_estimado_compra") or 0.0
            custo_mensalizado += sku.get("custo_mensalizado_compra") or sku.get("custo_estimado_compra") or 0.0
        capital_em_excesso += sku.get("valor_em_excesso_reais") or 0.0

    financeiro["custo_total_compras_sugeridas"] = custo_total
    financeiro["custo_mensalizado_compras_sugeridas"] = custo_mensalizado
    financeiro["saldo_projetado_apos_compras"] = faturamento_projetado - custo_mensalizado
    percentual = (custo_mensalizado / faturamento_projetado * 100) if faturamento_projetado > 0 else None
    financeiro["percentual_faturamento_comprometido"] = percentual
    financeiro["classificacao_saude_compra"] = classificar_saude_compra(percentual)
    financeiro["capital_em_excesso_reais"] = capital_em_excesso

    payload["financeiro"] = financeiro


def aplicar_promocao_planejada(payload: dict, sku_ou_categoria: str, ativar: bool) -> tuple[dict, str]:
    """Liga/desliga o efeito de uma promoção planejada no plano de compras
    já calculado (payload de `montar_payload`) — chamada pela ferramenta de
    chat `informar_promocao_planejada` (ver `FERRAMENTAS_CHAT`).

    O comprador só INFORMA a intenção (há ou não promoção planejada para
    este SKU/categoria); o efeito em si (`lift_promocao_disponivel`) já foi
    estimado em Python por `forecast.estimar_lift_promocao`, comparando
    histórico de dias com/sem promoção (ver `analysis.py`) — a IA nunca
    inventa nem ajusta esse número. Sem dado suficiente (`None`), a
    previsão não é alterada e isso é explicado na mensagem devolvida.

    Casa `sku_ou_categoria` contra o SKU exato ou a categoria do SKU
    (sem diferenciar maiúsculas/minúsculas), e é idempotente: ativar duas
    vezes (ou desativar sem nunca ter ativado) não aplica o lift duas
    vezes."""
    payload = copy.deepcopy(payload)
    hoje = pd.Timestamp(payload["data_referencia"])
    skus = payload.get("skus") or []
    alvo = (sku_ou_categoria or "").strip().lower()
    afetados = [s for s in skus if s.get("sku", "").lower() == alvo or (s.get("categoria") or "").lower() == alvo]
    if not afetados:
        return payload, f'Não encontrei nenhum SKU ou categoria "{sku_ou_categoria}" no plano atual.'

    ajustados: list[str] = []
    sem_dado: list[str] = []
    for sku in afetados:
        promocao_ja_ativa = bool(sku.get("promocao_planejada_ativa"))
        if ativar == promocao_ja_ativa:
            continue  # idempotente: já está no estado pedido

        if ativar:
            lift = sku.get("lift_promocao_disponivel")
            if lift is None:
                sem_dado.append(sku["sku"])
                continue
            nova_previsao = sku["previsao_demanda_diaria"] * (1 + lift)
            nova_velocidade = sku["velocidade_referencia"] * (1 + lift)
            fatores = dict(sku.get("fatores_previsao") or {})
            fatores["promocao_lift"] = lift
            sku["fatores_previsao"] = fatores
            sku["promocao_planejada_ativa"] = True
        else:
            lift_aplicado = (sku.get("fatores_previsao") or {}).get("promocao_lift")
            if lift_aplicado is None:
                continue
            nova_previsao = sku["previsao_demanda_diaria"] / (1 + lift_aplicado)
            nova_velocidade = sku["velocidade_referencia"] / (1 + lift_aplicado)
            fatores = dict(sku.get("fatores_previsao") or {})
            fatores.pop("promocao_lift", None)
            sku["fatores_previsao"] = fatores
            sku["promocao_planejada_ativa"] = False

        sku["previsao_demanda_diaria"] = nova_previsao
        # A taxa de compra já tem piso, teto e eventos: escala ela, não a previsão crua.
        sku["velocidade_referencia"] = nova_velocidade
        _recalcular_campos_dependentes_de_velocidade(sku, hoje)
        ajustados.append(sku["sku"])

    if ajustados:
        _recalcular_totais_financeiros_apos_ajuste(payload)

    acao = "ativada" if ativar else "desativada"
    mensagens = []
    if ajustados:
        mensagens.append(f"Promoção {acao} para: {', '.join(ajustados)}.")
    if sem_dado:
        mensagens.append(
            "Sem dado histórico suficiente (coluna 'em_promocao' na planilha de vendas) para estimar "
            f"o efeito em: {', '.join(sem_dado)} — previsão não ajustada para esses SKUs."
        )
    if not ajustados and not sem_dado:
        mensagens.append("Nenhuma mudança: já estava nesse estado.")

    return payload, " ".join(mensagens)


def aplicar_reforco_evento(
    payload: dict, sku_ou_categoria: str, evento_nome: str, multiplicador: float, eventos: list
) -> tuple[dict, str]:
    """Reforço de data comercial INFORMADO pelo lojista (ferramenta de chat
    `informar_reforco_evento`), para quando o histórico não tem a ocorrência
    anterior do evento (loja com menos de 1 ano). `multiplicador` é quanto a
    venda sobe DURANTE a janela do evento (3 = triplica); ele pesa na taxa pela
    fração do horizonte da compra (máx(30, prazo)) que a janela ocupa — mesma
    regra de `forecast.fator_eventos_no_horizonte`. Idempotente: informar de
    novo troca o reforço anterior; multiplicador 1 remove. Nunca soma em cima
    de um efeito já medido no histórico."""
    import forecast

    payload = copy.deepcopy(payload)
    if not (0.1 <= multiplicador <= 10):
        return payload, "O multiplicador precisa estar entre 0,1 e 10 (ex.: 3 = a venda triplica na data)."
    evento = next((e for e in eventos if e.nome.lower() == (evento_nome or "").strip().lower()), None)
    if evento is None:
        nomes = ", ".join(e.nome for e in eventos)
        return payload, f'Não conheço a data "{evento_nome}". Datas do calendário: {nomes}.'
    hoje = pd.Timestamp(payload["data_referencia"])
    alvo = (sku_ou_categoria or "").strip().lower()
    afetados = [
        s
        for s in payload.get("skus") or []
        if alvo in ("todos", "loja", "todos os produtos")
        or s.get("sku", "").lower() == alvo
        or (s.get("categoria") or "").lower() == alvo
    ]
    if not afetados:
        return payload, f'Não encontrei nenhum SKU ou categoria "{sku_ou_categoria}" no plano atual.'

    ajustados, ja_medidos, fora = [], [], 0
    for sku in afetados:
        fatores = dict(sku.get("fatores_previsao") or {})
        if evento.nome in str(fatores.get("evento", "")):
            ja_medidos.append(sku["sku"])
            continue
        horizonte = max(HORIZONTE_COBERTURA_ALVO_DIAS, int(sku.get("lead_time_dias") or 0))
        contexto = forecast.ContextoPrevisao(
            eventos=[evento], fator_evento_por_categoria={("_", evento.nome): float(multiplicador)}
        )
        fator_novo, nomes = forecast.fator_eventos_no_horizonte(hoje, horizonte, "_", contexto)
        reforcos = dict(sku.get("reforco_evento_manual") or {})
        fator_antigo = float(reforcos.pop(evento.nome, 1.0))
        if not nomes:
            fator_novo = 1.0
            fora += 1
        if multiplicador != 1 and nomes:
            reforcos[evento.nome] = fator_novo
        if abs(fator_novo - fator_antigo) < 1e-12:
            continue
        sku["velocidade_referencia"] = sku["velocidade_referencia"] / fator_antigo * fator_novo
        sku["reforco_evento_manual"] = reforcos
        _recalcular_campos_dependentes_de_velocidade(sku, hoje)
        ajustados.append(sku["sku"])

    if ajustados:
        _recalcular_totais_financeiros_apos_ajuste(payload)
    mensagens = []
    if ajustados:
        mensagens.append(
            f"Reforço de {evento.nome} ({multiplicador:g}x na data, informado pelo lojista) aplicado em "
            f"{len(ajustados)} SKU(s): {', '.join(ajustados[:20])}{'…' if len(ajustados) > 20 else ''}."
        )
    if ja_medidos:
        mensagens.append(
            f"{len(ja_medidos)} SKU(s) já usam o efeito de {evento.nome} medido no histórico — não somei o informado."
        )
    if fora and not ajustados:
        mensagens.append(f"{evento.nome} não cai no período coberto por esta compra — nada mudou.")
    return payload, " ".join(mensagens) or "Nenhuma mudança: já estava nesse estado."
