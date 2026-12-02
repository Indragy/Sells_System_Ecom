"""Alfred Lucro Máximo: rentabilidade real e saúde financeira de cada compra.

Para cada produto: lucro, margem e ROI reais (núcleo financeiro com os
parâmetros do canal), giro esperado, payback do lote e a projeção de caixa
semanal em três cenários. Regras de bloqueio: margem abaixo do mínimo,
payback acima do limite ou caixa projetado abaixo do mínimo (ou negativo)
em qualquer semana bloqueiam a recomendação — e o Alfred calcula o ajuste
(menor quantidade, preço mínimo, custo máximo de outro fornecedor).
"""

from __future__ import annotations

import math

import parametros_financeiros as pf
from documentos import _formatar_moeda as reais
from documentos import _formatar_percentual as percentual
from nucleo_financeiro import (
    giro,
    lucro_unitario_real,
    payback_lote_dias,
    projetar_fluxo_caixa_semanal,
    receita_liquida_unitaria,
)

SEMANAS_PROJECAO = 12
CENARIOS = ("conservador", "base", "otimista")
METRICAS_SCORE = ("margem", "roi", "giro", "payback", "caixa")


class ProdutoInvalido(ValueError):
    pass


def _numero(produto: dict, campo: str, obrigatorio: bool = True) -> float | None:
    valor = produto.get(campo)
    if valor is None or valor == "":
        if obrigatorio:
            raise ProdutoInvalido(f"{produto.get('sku') or 'produto'}: falta '{campo}'.")
        return None
    try:
        numero = float(valor)
    except (TypeError, ValueError) as exc:
        raise ProdutoInvalido(f"'{campo}' precisa ser número.") from exc
    if not math.isfinite(numero) or numero < 0:
        raise ProdutoInvalido(f"'{campo}' precisa ser um número maior ou igual a zero.")
    return numero


def produto_da_analise(linha: dict, canal: str) -> dict:
    """Converte um SKU do payload da análise no formato de produto daqui."""
    return {
        "sku": linha.get("sku"),
        "produto": linha.get("produto"),
        "canal": canal,
        "preco_venda": linha.get("preco_venda_medio"),
        "custo_desembarcado_unitario": linha.get("custo_total_unitario"),
        "quantidade": linha.get("quantidade_sugerida"),
        "demanda_diaria": linha.get("previsao_demanda_diaria"),
        "demanda_diaria_pessimista": linha.get("previsao_pessimista"),
        "demanda_diaria_otimista": linha.get("previsao_otimista"),
        "estoque_atual": linha.get("posicao_estoque", linha.get("estoque_atual")),
        "lead_time_dias": linha.get("lead_time_dias"),
        "fonte": "análise das planilhas (vendas, estoque e fornecedores)",
    }


def _demandas_por_cenario(produto: dict, demanda: float, parametros: dict) -> tuple[dict[str, float], str]:
    pessimista = produto.get("demanda_diaria_pessimista")
    otimista = produto.get("demanda_diaria_otimista")
    if pessimista is not None and otimista is not None:
        return (
            {"conservador": float(pessimista), "base": demanda, "otimista": float(otimista)},
            "cenários pela previsão de demanda da análise (intervalo P10/P90)",
        )
    fatores = parametros.get("cenarios") or {}
    return (
        {c: demanda * float(fatores.get(c) if fatores.get(c) is not None else 1.0) for c in CENARIOS},
        "cenários pelos multiplicadores de venda configurados nos parâmetros",
    )


def _projecao(
    *,
    quantidade: float,
    custo_unitario: float,
    receita_liquida: float,
    demanda_diaria: float,
    produto: dict,
    caixa_inicial: float,
    repasse: int,
    despesas: float,
) -> list:
    return projetar_fluxo_caixa_semanal(
        caixa_inicial=caixa_inicial,
        estoque_inicial=produto["_estoque"],
        quantidade_lote=quantidade,
        custo_lote_total=quantidade * custo_unitario,
        prazo_pagamento_fornecedor_dias=produto["_prazo_pagamento"],
        lead_time_dias=produto["_lead_time"],
        venda_semanal_esperada=demanda_diaria * 7,
        receita_liquida_por_unidade=receita_liquida,
        prazo_repasse_dias=repasse,
        semanas=SEMANAS_PROJECAO,
        despesas_fixas_semanais=despesas,
    )


def avaliar_produto(produto: dict, parametros: dict) -> dict:
    """Métricas, projeção por cenário, bloqueios e ajustes de um produto."""
    canal = str(produto.get("canal") or "").strip()
    if not canal:
        raise ProdutoInvalido("Informe o canal de venda (ex.: Shopee, Mercado Livre, Loja própria).")
    preco = _numero(produto, "preco_venda")
    custo = _numero(produto, "custo_desembarcado_unitario")
    quantidade = _numero(produto, "quantidade")
    demanda = _numero(produto, "demanda_diaria")
    lacunas: list[str] = []
    custos, lacunas_canal = pf.custos_do_canal(parametros, canal)
    repasse, lacunas_repasse = pf.prazo_repasse(parametros, canal)
    lacunas += lacunas_canal + lacunas_repasse
    produto = {
        **produto,
        "_estoque": _numero(produto, "estoque_atual", False) or 0.0,
        "_lead_time": int(_numero(produto, "lead_time_dias", False) or 0),
        "_prazo_pagamento": int(_numero(produto, "prazo_pagamento_dias", False) or 0),
    }
    if produto.get("lead_time_dias") is None:
        lacunas.append("lead time não informado (considerado 0 dia)")
    if produto.get("prazo_pagamento_dias") is None:
        lacunas.append("prazo de pagamento ao fornecedor não informado (considerado à vista)")
    limites = parametros.get("limites") or {}
    caixa_cfg = parametros.get("caixa") or {}
    caixa_atual = caixa_cfg.get("caixa_atual")
    if caixa_atual is None:
        lacunas.append("caixa atual não configurado: projeção começa em R$ 0")
    despesas = float(caixa_cfg.get("despesas_fixas_semanais") or 0)

    lucro = lucro_unitario_real(preco, custo, custos)
    liquida = receita_liquida_unitaria(preco, custos)
    investimento = quantidade * custo
    payback = payback_lote_dias(
        investimento, liquida, demanda, produto["_lead_time"], repasse, produto["_prazo_pagamento"]
    )
    # Estoque médio do período: o atual mais metade do lote (o lote entra e vai saindo).
    giro_mensal = giro(demanda * 30, produto["_estoque"] + quantidade / 2)
    demandas, origem_cenarios = _demandas_por_cenario(produto, demanda, parametros)

    def projetar(q: float, cenario_demanda: float) -> list:
        return _projecao(
            quantidade=q,
            custo_unitario=custo,
            receita_liquida=liquida,
            demanda_diaria=cenario_demanda,
            produto=produto,
            caixa_inicial=float(caixa_atual or 0),
            repasse=repasse,
            despesas=despesas,
        )

    projecoes = {c: [s.como_dict() for s in projetar(quantidade, d)] for c, d in demandas.items()}
    sem_compra = [s.como_dict() for s in projetar(0, demandas["base"])]
    menor_caixa = min(s["saldo_final"] for s in projecoes["conservador"])

    piso_caixa = float(limites.get("caixa_minimo") or 0)
    bloqueios: list[str] = []
    margem_min = limites.get("margem_minima_percentual")
    payback_max = limites.get("payback_maximo_dias")
    if lucro["lucro_unitario"] < 0:
        # Prejuízo por unidade bloqueia SEMPRE, com ou sem margem mínima configurada.
        bloqueios.append(f"prejuízo de {reais(-lucro['lucro_unitario'])} por unidade vendida (margem negativa)")
    if margem_min is None:
        lacunas.append("margem mínima não configurada: regra de margem não aplicada")
    elif lucro["margem_percentual"] is None or lucro["margem_percentual"] < margem_min:
        margem_real = percentual(lucro["margem_percentual"] or 0)
        bloqueios.append(f"margem real de {margem_real}% abaixo do mínimo de {percentual(margem_min)}%")
    if payback_max is None:
        lacunas.append("payback máximo não configurado: regra de payback não aplicada")
    elif payback is None:
        bloqueios.append("o lote não se paga (cada venda não cobre os custos de vender)")
    elif payback > payback_max:
        bloqueios.append(f"payback de {payback} dias acima do limite de {percentual(payback_max)} dias")
    if menor_caixa < piso_caixa:
        bloqueios.append(
            f"no cenário conservador o caixa chega a {reais(menor_caixa)}, abaixo do mínimo de {reais(piso_caixa)}"
        )

    ajustes = _ajustes(
        bloqueios=bloqueios,
        quantidade=quantidade,
        custo=custo,
        preco=preco,
        custos=custos,
        margem_min=margem_min,
        projetar=lambda q: min(s.saldo_final for s in projetar(q, demandas["conservador"])),
        piso_caixa=piso_caixa,
    )
    confianca = "alta" if not lacunas else ("média" if len(lacunas) <= 3 else "baixa")
    return {
        "sku": produto.get("sku"),
        "produto": produto.get("produto"),
        "canal": canal,
        "quantidade": quantidade,
        "investimento": round(investimento, 2),
        "lucro": lucro,
        "margem_percentual": lucro["margem_percentual"],
        "roi_percentual": lucro["roi_percentual"],
        "giro_mensal": giro_mensal,
        "payback_dias": payback,
        "menor_caixa_conservador": menor_caixa,
        "projecao": projecoes,
        "projecao_sem_compra": sem_compra,
        "decisao": "bloqueado" if bloqueios else "aprovavel",
        "bloqueios": bloqueios,
        "ajustes_sugeridos": ajustes,
        "premissas": [
            "lucro = preço − custo desembarcado − comissão − taxa fixa − frete − imposto − embalagem − CAC − devolução",
            f"taxas do canal {canal} pelos parâmetros da empresa",
            origem_cenarios,
            f"caixa projetado por {SEMANAS_PROJECAO} semanas, com o lote pago no prazo e vendido após a chegada",
        ],
        "fonte": produto.get("fonte") or "dados informados pelo usuário",
        "lacunas": lacunas,
        "confianca": confianca,
    }


def _ajustes(*, bloqueios, quantidade, custo, preco, custos, margem_min, projetar, piso_caixa) -> list[str]:
    if not bloqueios:
        return []
    ajustes: list[str] = []
    soma_pct = (
        custos.comissao_percentual + custos.imposto_venda_percentual + custos.provisao_devolucao_percentual
    ) / 100
    fixos = custos.taxa_fixa_pedido + custos.frete_subsidiado + custos.embalagem + custos.cac
    if margem_min is not None:
        fracao = 1 - soma_pct - margem_min / 100
        if fracao > 0:
            preco_min = (custo + fixos) / fracao
            if preco_min > preco:
                ajustes.append(f"preço mínimo para {percentual(margem_min)}% de margem: {reais(preco_min)}")
            custo_max = preco * fracao - fixos
            if custo_max < custo:
                if custo_max > 0:
                    ajustes.append(f"outro fornecedor com custo desembarcado até {reais(custo_max)}/un.")
                else:
                    ajustes.append("a este preço nenhum custo de compra atinge a margem mínima")
    if projetar(quantidade) < piso_caixa:
        # Maior quantidade que mantém o caixa acima do mínimo (busca binária).
        baixo, alto = 0, int(quantidade)
        while baixo < alto:
            meio = (baixo + alto + 1) // 2
            if projetar(meio) >= piso_caixa:
                baixo = meio
            else:
                alto = meio - 1
        if baixo > 0:
            ajustes.append(f"comprar no máximo {baixo} un. mantém o caixa acima do mínimo no cenário conservador")
        else:
            ajustes.append("o caixa não comporta esta compra agora: adie ou negocie prazo de pagamento maior")
    return ajustes


def ranquear(avaliacoes: list[dict], parametros: dict) -> list[dict]:
    """Score de 0 a 100 combinando margem, ROI, giro, payback (menor é
    melhor) e impacto no caixa, com os pesos dos parâmetros. Cada métrica é
    normalizada entre o pior e o melhor produto da lista."""
    pesos = {m: float((parametros.get("pesos_score") or {}).get(m) or 0) for m in METRICAS_SCORE}
    soma_pesos = sum(pesos.values()) or 1.0
    brutos = {
        "margem": [a["margem_percentual"] for a in avaliacoes],
        "roi": [a["roi_percentual"] for a in avaliacoes],
        "giro": [a["giro_mensal"] for a in avaliacoes],
        "payback": [None if a["payback_dias"] is None else -a["payback_dias"] for a in avaliacoes],
        "caixa": [a["menor_caixa_conservador"] for a in avaliacoes],
    }
    normalizados: dict[str, list[float]] = {}
    for metrica, valores in brutos.items():
        presentes = [v for v in valores if v is not None]
        menor, maior = (min(presentes), max(presentes)) if presentes else (0, 0)
        normalizados[metrica] = [
            0.0 if v is None else (1.0 if maior == menor else (v - menor) / (maior - menor)) for v in valores
        ]
    resultado = []
    for i, avaliacao in enumerate(avaliacoes):
        score = sum(pesos[m] * normalizados[m][i] for m in METRICAS_SCORE) / soma_pesos * 100
        resultado.append({**avaliacao, "score": round(score, 1)})
    # Bloqueados vão para o fim, mesmo com score alto.
    resultado.sort(key=lambda a: (a["decisao"] == "bloqueado", -a["score"]))
    for posicao, avaliacao in enumerate(resultado, start=1):
        avaliacao["posicao"] = posicao
    return resultado


def avaliar_e_ranquear(produtos: list[dict], parametros: dict) -> dict:
    avaliacoes, erros = [], []
    for produto in produtos:
        try:
            avaliacoes.append(avaliar_produto(produto, parametros))
        except ProdutoInvalido as exc:
            erros.append(str(exc))
    return {"ranking": ranquear(avaliacoes, parametros) if avaliacoes else [], "erros": erros}
