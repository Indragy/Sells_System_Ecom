"""Pipeline do modo Análise Completa:
1. concorrência, 2. anúncios pagos, 3. tendências (cada um pelos conectores
configurados; os que faltam viram aviso), 4. cruzamento com a margem real
(núcleo financeiro) e 5. rascunhos de conteúdo (nada é publicado)."""

from __future__ import annotations

import statistics
from datetime import date

import parametros_financeiros as pf
from mercado.conectores import MODULOS, Conector, FonteIndisponivel, conectores_padrao
from nucleo_financeiro import lucro_unitario_real

MAX_TERMOS = 10


def _indicadores(evidencias: dict[str, list[dict]]) -> dict:
    concorrentes = evidencias.get("concorrencia") or []
    precos = [float(e["preco"]) for e in concorrentes if isinstance(e.get("preco"), int | float)]
    vendas = [float(e["vendas_estimadas"]) for e in concorrentes if isinstance(e.get("vendas_estimadas"), int | float)]
    notas = [float(e["avaliacao"]) for e in concorrentes if isinstance(e.get("avaliacao"), int | float)]
    tendencias = [
        float(e["pontuacao_tendencia"])
        for e in evidencias.get("tendencias") or []
        if isinstance(e.get("pontuacao_tendencia"), int | float)
    ]
    return {
        "anuncios_concorrentes": len(concorrentes),
        "preco_mediano_mercado": round(statistics.median(precos), 2) if precos else None,
        "preco_minimo_mercado": min(precos) if precos else None,
        "vendas_estimadas_total": sum(vendas) if vendas else None,
        "avaliacao_media": round(statistics.mean(notas), 2) if notas else None,
        "anuncios_pagos_ativos": len(evidencias.get("anuncios_pagos") or [])
        if "anuncios_pagos" in evidencias
        else None,
        "tendencia_media": round(statistics.mean(tendencias), 1) if tendencias else None,
    }


def _viabilidade(item: dict, indicadores: dict, parametros: dict) -> dict:
    """Margem real vendendo ao preço mediano do mercado (ou ao preço que o usuário pretende)."""
    custo = item.get("custo_desembarcado_unitario")
    canal = item.get("canal")
    preco = item.get("preco_venda") or indicadores["preco_mediano_mercado"]
    lacunas = []
    if custo is None:
        lacunas.append("custo desembarcado não informado: viabilidade não calculada")
    if not canal:
        lacunas.append("canal de venda não informado: viabilidade não calculada")
    if preco is None:
        lacunas.append("sem preço de venda: nenhuma fonte de concorrência trouxe preço e o usuário não informou")
    if lacunas:
        return {"calculada": False, "lacunas": lacunas}
    custos, lacunas_canal = pf.custos_do_canal(parametros, canal)
    lucro = lucro_unitario_real(float(preco), float(custo), custos)
    margem_min = (parametros.get("limites") or {}).get("margem_minima_percentual")
    return {
        "calculada": True,
        "preco_considerado": float(preco),
        "origem_preco": "informado pelo usuário" if item.get("preco_venda") else "mediana dos concorrentes",
        "lucro": lucro,
        "atinge_margem_minima": None if margem_min is None else (lucro["margem_percentual"] or 0) >= margem_min,
        "lacunas": lacunas_canal + ([] if margem_min is not None else ["margem mínima não configurada"]),
    }


def pontuar_oportunidade(oportunidade: dict, parametros: dict) -> float:
    """0 a 100: média dos componentes disponíveis — tendência (0–100 da
    fonte), margem real (100 quando chega ao dobro da margem mínima) e
    pouca concorrência paga (menos anúncios ativos = mais espaço)."""
    ind = oportunidade["indicadores"]
    componentes = []
    if ind.get("tendencia_media") is not None:
        componentes.append(max(0.0, min(100.0, ind["tendencia_media"])))
    viab = oportunidade["viabilidade"]
    if viab.get("calculada") and viab["lucro"]["margem_percentual"] is not None:
        alvo = 2 * float((parametros.get("limites") or {}).get("margem_minima_percentual") or 15)
        componentes.append(max(0.0, min(100.0, viab["lucro"]["margem_percentual"] / alvo * 100)))
    if ind.get("anuncios_pagos_ativos") is not None:
        componentes.append(max(0.0, 100.0 - ind["anuncios_pagos_ativos"] * 4))
    return round(sum(componentes) / len(componentes), 1) if componentes else 0.0


def _veredito(oportunidade: dict) -> str:
    viab = oportunidade["viabilidade"]
    if not viab.get("calculada") or viab.get("atinge_margem_minima") is None:
        return "indefinido: falta dado para medir a margem"
    if not viab["atinge_margem_minima"]:
        return "não vale entrar: a margem real ao preço de mercado fica abaixo do mínimo"
    ind = oportunidade["indicadores"]
    sem_mercado = (
        not ind["anuncios_concorrentes"] and ind["tendencia_media"] is None and ind["anuncios_pagos_ativos"] is None
    )
    if sem_mercado:
        return "margem ok, mas sem dados de mercado: configure as fontes para confirmar a demanda"
    if oportunidade["score"] >= 50:
        return "vale entrar"
    return "margem ok, mas sinais de mercado fracos: entre com lote pequeno ou espere"


def analisar_mercado(itens: list[dict], parametros: dict, conectores: list[Conector] | None = None) -> dict:
    """`itens`: [{"termo", "custo_desembarcado_unitario"?, "preco_venda"?, "canal"?}]."""
    itens = [i for i in itens if str(i.get("termo") or "").strip()][:MAX_TERMOS]
    if not itens:
        raise ValueError("Informe ao menos um produto ou termo para analisar.")
    conectores = conectores if conectores is not None else conectores_padrao()
    avisos = [
        f"{c.nome}: não configurado ({', '.join(c.variaveis)}) — módulo segue sem esta fonte"
        for c in conectores
        if not c.configurado()
    ]
    oportunidades = []
    for item in itens:
        termo = str(item["termo"]).strip()[:120]
        evidencias: dict[str, list[dict]] = {}
        for conector in conectores:
            if not conector.configurado():
                continue
            try:
                evidencias.setdefault(conector.modulo, []).extend(conector.buscar(termo))
            except (FonteIndisponivel, OSError, ValueError, KeyError) as exc:
                avisos.append(f"{conector.nome} falhou para '{termo}': {exc}")
        indicadores = _indicadores(evidencias)
        oportunidade = {
            "termo": termo,
            "indicadores": indicadores,
            "evidencias": {m: e[:10] for m, e in evidencias.items()},
            "viabilidade": _viabilidade(item, indicadores, parametros),
        }
        oportunidade["score"] = pontuar_oportunidade(oportunidade, parametros)
        oportunidade["veredito"] = _veredito(oportunidade)
        oportunidades.append(oportunidade)
    oportunidades.sort(key=lambda o: -o["score"])
    configurados = [c for c in conectores if c.configurado()]
    return {
        "data": date.today().isoformat(),
        "oportunidades": oportunidades,
        "fontes": [c.status() for c in conectores],
        "modulos": MODULOS,
        "avisos": avisos,
        "premissas": [
            "preço de mercado = mediana dos anúncios concorrentes encontrados",
            "score = média de tendência, margem real (vs. dobro da margem mínima) e espaço na concorrência paga",
            "só fontes oficiais ou fornecedores autorizados; nenhuma página é raspada",
        ],
        "confianca": "baixa" if not configurados else ("média" if len(configurados) < len(conectores) else "alta"),
    }
