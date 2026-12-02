"""Calculadora de cotação de produtos (modo Econômico).

Recebe fornecedores com preços por faixa de quantidade, MOQ, frete, impostos
e prazos; devolve o custo desembarcado por unidade de cada um, a quantidade
ótima de compra (menor custo por unidade sem passar da cobertura máxima),
a comparação lado a lado, a economia estimada e o alerta de capital parado.
Os prazos também pesam: quem entrega depois de o estoque acabar perde para
quem chega a tempo, e o prazo de pagamento vira desconto pelo custo de capital
(quando configurado). Os fornecedores da tela ficam salvos por empresa e o
chat usa os mesmos. Tudo determinístico; a IA só chama `calcular_cotacao` e
explica.
"""

from __future__ import annotations

import csv
import io
import math

import dados_empresa
from documentos import _formatar_moeda as reais
from nucleo_financeiro import cobertura_dias, custo_desembarcado_unitario

MAX_FORNECEDORES = 30
MAX_FAIXAS = 20
COLUNAS_CSV = (
    "fornecedor",
    "quantidade_minima_faixa",
    "preco_unitario",
    "moq",
    "frete_total",
    "impostos_percentual",
    "outras_taxas_total",
    "prazo_entrega_dias",
    "prazo_pagamento_dias",
)
_OBRIGATORIAS_CSV = ("fornecedor", "preco_unitario")
CHAVE_SALVOS = "cotacao_fornecedores"


class CotacaoInvalida(ValueError):
    pass


def _num(valor, nome: str, padrao: float | None = 0.0, minimo: float = 0.0) -> float | None:
    if valor is None or (isinstance(valor, str) and not valor.strip()):
        return padrao
    if isinstance(valor, str):
        valor = valor.strip().replace("R$", "").replace(" ", "")
        if "," in valor:  # 1.234,56 -> 1234.56
            valor = valor.replace(".", "").replace(",", ".")
    try:
        numero = float(valor)
    except (TypeError, ValueError) as exc:
        raise CotacaoInvalida(f"'{nome}' precisa ser um número (recebido: {valor!r}).") from exc
    if not math.isfinite(numero) or numero < minimo:
        raise CotacaoInvalida(f"'{nome}' precisa ser um número maior ou igual a {minimo:g}.")
    return numero


def normalizar_fornecedor(bruto: dict) -> dict:
    """Valida e completa um fornecedor. Levanta CotacaoInvalida com mensagem clara."""
    nome = str(bruto.get("nome") or bruto.get("fornecedor") or "").strip()
    if not nome:
        raise CotacaoInvalida("Todo fornecedor precisa de um nome.")
    faixas_brutas = bruto.get("faixas") or []
    if not faixas_brutas and bruto.get("preco_unitario") is not None:
        faixas_brutas = [{"quantidade_minima": 1, "preco_unitario": bruto["preco_unitario"]}]
    if not faixas_brutas or len(faixas_brutas) > MAX_FAIXAS:
        raise CotacaoInvalida(f"{nome}: informe de 1 a {MAX_FAIXAS} faixas de preço.")
    faixas = sorted(
        (
            {
                "quantidade_minima": _num(f.get("quantidade_minima"), f"{nome}: quantidade mínima da faixa", 1, 1),
                "preco_unitario": _num(f.get("preco_unitario"), f"{nome}: preço unitário", None),
            }
            for f in faixas_brutas
        ),
        key=lambda f: f["quantidade_minima"],
    )
    if any(f["preco_unitario"] is None for f in faixas):
        raise CotacaoInvalida(f"{nome}: toda faixa precisa de preço unitário.")
    return {
        "nome": nome,
        "faixas": faixas,
        "moq": int(_num(bruto.get("moq"), f"{nome}: MOQ", 1, 1)),
        "frete_total": _num(bruto.get("frete_total"), f"{nome}: frete"),
        "impostos_percentual": _num(bruto.get("impostos_percentual"), f"{nome}: impostos %"),
        "outras_taxas_total": _num(bruto.get("outras_taxas_total"), f"{nome}: outras taxas"),
        "prazo_entrega_dias": _num(bruto.get("prazo_entrega_dias"), f"{nome}: prazo de entrega", None),
        "prazo_pagamento_dias": _num(bruto.get("prazo_pagamento_dias"), f"{nome}: prazo de pagamento", None),
    }


def preco_da_faixa(faixas: list[dict], quantidade: float) -> float:
    """Preço da maior faixa cuja quantidade mínima cabe na quantidade comprada."""
    valido = [f for f in faixas if f["quantidade_minima"] <= quantidade]
    return (valido[-1] if valido else faixas[0])["preco_unitario"]


def custo_unitario_em(fornecedor: dict, quantidade: float) -> float:
    preco = preco_da_faixa(fornecedor["faixas"], quantidade)
    impostos = preco * quantidade * fornecedor["impostos_percentual"] / 100
    return custo_desembarcado_unitario(
        quantidade, preco, fornecedor["frete_total"], impostos, fornecedor["outras_taxas_total"]
    )


def _quantidades_candidatas(fornecedor: dict, teto: int | None) -> list[int]:
    moq = fornecedor["moq"]
    candidatas = {moq} | {int(math.ceil(f["quantidade_minima"])) for f in fornecedor["faixas"]}
    if teto is not None:
        candidatas.add(teto)
    return sorted(q for q in candidatas if q >= moq and (teto is None or q <= teto))


def calcular_cotacao(
    fornecedores: list[dict],
    *,
    demanda_diaria: float | None,
    estoque_atual: float = 0.0,
    cobertura_maxima_dias: float | None = None,
    quantidade_desejada: float | None = None,
    custo_capital_mensal_percentual: float | None = None,
    fonte: str = "cotação informada pelo usuário",
) -> dict:
    """Compara fornecedores e escolhe quantidade e fornecedor de menor custo
    desembarcado por unidade, respeitando MOQ e a cobertura máxima.

    Com `quantidade_desejada`, compara todos na mesma quantidade (arredondada
    para cima até o MOQ de cada um). Sem ela, a quantidade ótima é a de menor
    custo unitário até a cobertura máxima; sem cobertura máxima configurada,
    usa o MOQ (a menor compra possível) e avisa a lacuna.

    Ordem da escolha: primeiro quem chega antes de o estoque acabar (prazo de
    entrega ≤ dias de estoque); entre eles, o menor custo efetivo por unidade
    (custo desembarcado trazido a valor presente pelo prazo de pagamento)."""
    if not fornecedores:
        raise CotacaoInvalida("Informe ao menos um fornecedor.")
    if len(fornecedores) > MAX_FORNECEDORES:
        raise CotacaoInvalida(f"No máximo {MAX_FORNECEDORES} fornecedores por cotação.")
    normalizados = [normalizar_fornecedor(f) for f in fornecedores]
    demanda = _num(demanda_diaria, "demanda diária", None)
    estoque = _num(estoque_atual, "estoque atual")
    cobertura_max = _num(cobertura_maxima_dias, "cobertura máxima", None)
    desejada = _num(quantidade_desejada, "quantidade desejada", None, 1)
    juros = _num(custo_capital_mensal_percentual, "custo de capital mensal", None)

    lacunas: list[str] = []
    premissas = [
        "custo desembarcado = (preço da faixa × quantidade + frete + impostos + outras taxas) ÷ quantidade",
        "impostos de entrada incidem sobre o valor da mercadoria",
        "frete e outras taxas são do pedido inteiro e se diluem na quantidade",
        "primeiro vence quem entrega antes de o estoque acabar; entre esses, o menor custo efetivo por unidade",
    ]
    dias_de_estoque = estoque / demanda if demanda else None
    if dias_de_estoque is not None:
        premissas.append(f"o estoque atual dura {dias_de_estoque:.0f} dias na venda média informada")
    if juros is None:
        if any(f["prazo_pagamento_dias"] for f in normalizados):
            lacunas.append("custo de capital não configurado: o prazo de pagamento não entrou na conta")
    else:
        premissas.append(
            f"pagar depois vale dinheiro: custo efetivo = custo desembarcado ÷ (1 + {juros:g}% ao mês)^(prazo/30)"
        )
    if demanda is None or demanda == 0:
        lacunas.append("venda média diária não informada: cobertura e capital parado não podem ser medidos")
    teto = None
    if desejada is None:
        if cobertura_max is None:
            lacunas.append("cobertura máxima de estoque não configurada: usei o MOQ de cada fornecedor")
        elif demanda:
            teto = max(int(math.floor(demanda * cobertura_max - estoque)), 0)
            premissas.append(f"quantidade limitada a {cobertura_max:g} dias de cobertura (estoque + compra)")
            if teto == 0:
                lacunas.append("o estoque atual já cobre a cobertura máxima: não é preciso comprar agora")

    linhas = []
    for f in normalizados:
        if desejada is not None:
            quantidade = max(int(math.ceil(desejada)), f["moq"])
        elif teto is not None:
            candidatas = _quantidades_candidatas(f, teto) or [f["moq"]]
            quantidade = min(candidatas, key=lambda q: (round(custo_unitario_em(f, q), 6), q))
        else:
            quantidade = f["moq"]
        unitario = custo_unitario_em(f, quantidade)
        cobertura = cobertura_dias(estoque + quantidade, demanda) if demanda else None
        alerta = None
        capital_parado = 0.0
        if cobertura is not None and cobertura_max is not None and cobertura > cobertura_max:
            excedente = estoque + quantidade - demanda * cobertura_max
            capital_parado = round(excedente * unitario, 2)
            alerta = (
                f"Capital parado: {quantidade} un. deixam {cobertura:.0f} dias de estoque (máximo {cobertura_max:g}); "
                f"{reais(capital_parado)} ficariam imobilizados além do necessário."
            )
        linhas.append(
            {
                "fornecedor": f["nome"],
                "quantidade": quantidade,
                "moq": f["moq"],
                "preco_unitario_faixa": preco_da_faixa(f["faixas"], quantidade),
                "custo_desembarcado_unitario": round(unitario, 4),
                "custo_total": round(unitario * quantidade, 2),
                "cobertura_dias": None if cobertura is None else round(cobertura, 1),
                "prazo_entrega_dias": f["prazo_entrega_dias"],
                "prazo_pagamento_dias": f["prazo_pagamento_dias"],
                "alerta_capital_parado": alerta,
                "capital_parado_reais": capital_parado,
            }
        )
        prazo = f["prazo_entrega_dias"]
        chega_a_tempo = None
        alerta_ruptura = None
        if prazo is None:
            lacunas.append(f"{f['nome']}: prazo de entrega não informado")
        elif dias_de_estoque is not None:
            chega_a_tempo = prazo <= dias_de_estoque
            if not chega_a_tempo:
                dias_sem = prazo - dias_de_estoque
                alerta_ruptura = (
                    f"Falta de estoque: entrega em {prazo:g} dias, mas o estoque acaba em {dias_de_estoque:.0f}; "
                    f"cerca de {dias_sem:.0f} dias sem produto (~{demanda * dias_sem:.0f} un. de venda perdida)."
                )
        efetivo = unitario
        if juros is not None and f["prazo_pagamento_dias"]:
            efetivo = unitario / (1 + juros / 100) ** (f["prazo_pagamento_dias"] / 30)
        linhas[-1].update(
            {
                "custo_efetivo_unitario": round(efetivo, 4),
                "chega_a_tempo": chega_a_tempo,
                "alerta_ruptura": alerta_ruptura,
            }
        )

    linhas.sort(
        key=lambda linha: (linha["chega_a_tempo"] is False, linha["custo_efetivo_unitario"], linha["quantidade"])
    )
    melhor = linhas[0]
    economia = None
    motivo = "menor custo efetivo por unidade"
    if melhor["chega_a_tempo"] is False:
        motivo = "nenhum fornecedor entrega antes de o estoque acabar; este é o de menor custo efetivo"
    if len(linhas) > 1:
        segunda = linhas[1]
        por_unidade = segunda["custo_efetivo_unitario"] - melhor["custo_efetivo_unitario"]
        if por_unidade >= 0:
            economia = {
                "comparado_com": segunda["fornecedor"],
                "reais": round(por_unidade * melhor["quantidade"], 2),
                "percentual": round(por_unidade / segunda["custo_efetivo_unitario"] * 100, 2)
                if segunda["custo_efetivo_unitario"]
                else None,
            }
        else:
            motivo = (
                f"custa {reais(-por_unidade)}/un. a mais que {segunda['fornecedor']}, "
                "mas é o mais barato entre os que entregam antes de o estoque acabar"
            )
    confianca = "alta" if not lacunas else ("média" if len(lacunas) <= 2 else "baixa")
    return {
        "comparacao": linhas,
        "recomendacao": {
            "fornecedor": melhor["fornecedor"],
            "quantidade": melhor["quantidade"],
            "custo_desembarcado_unitario": melhor["custo_desembarcado_unitario"],
            "custo_total": melhor["custo_total"],
            "custo_efetivo_unitario": melhor["custo_efetivo_unitario"],
            "alerta_capital_parado": melhor["alerta_capital_parado"],
            "alerta_ruptura": melhor["alerta_ruptura"],
            "motivo": motivo,
        },
        "economia_estimada": economia,
        "alerta_fornecedor_unico": (
            f"Só {melhor['fornecedor']} foi cotado: sem plano B nem base de comparação. "
            "Cote ao menos mais 2 fornecedores antes de fechar."
            if len(linhas) == 1
            else None
        ),
        "premissas": premissas,
        "fonte": fonte,
        "lacunas": lacunas,
        "confianca": confianca,
    }


def ler_fornecedores_salvos(tenant_id: str) -> list[dict]:
    salvos = dados_empresa.ler(tenant_id, CHAVE_SALVOS)
    return salvos if isinstance(salvos, list) else []


def salvar_fornecedores(tenant_id: str, fornecedores: list) -> list[dict]:
    """Valida e guarda os fornecedores da tela de cotação (os mesmos que o chat usa)."""
    if not isinstance(fornecedores, list) or len(fornecedores) > MAX_FORNECEDORES:
        raise CotacaoInvalida(f"Envie uma lista de até {MAX_FORNECEDORES} fornecedores.")
    limpos = [normalizar_fornecedor(f) for f in fornecedores if isinstance(f, dict)]
    dados_empresa.gravar(tenant_id, CHAVE_SALVOS, limpos)
    return limpos


def importar_cotacoes(texto: str) -> tuple[list[dict], list[str]]:
    """Lê cotações coladas (CSV com ';' ou ',' ou tabela copiada de planilha,
    separada por tabulação). Uma linha por faixa de preço; linhas do mesmo
    fornecedor se juntam. Devolve (fornecedores, erros por linha)."""
    texto = (texto or "").strip().lstrip("﻿")
    if not texto:
        return [], ["Nada para importar: cole o conteúdo da planilha ou do CSV."]
    if len(texto) > 200_000:
        return [], ["Conteúdo grande demais (máx. 200 mil caracteres)."]
    primeira = texto.splitlines()[0]
    separador = "\t" if "\t" in primeira else (";" if primeira.count(";") >= primeira.count(",") else ",")
    leitor = csv.DictReader(io.StringIO(texto), delimiter=separador)
    cabecalho = [(c or "").strip().lower() for c in (leitor.fieldnames or [])]
    faltando = [c for c in _OBRIGATORIAS_CSV if c not in cabecalho]
    if faltando:
        return [], [
            f"Faltam as colunas: {', '.join(faltando)}. Colunas aceitas: {', '.join(COLUNAS_CSV)}.",
        ]
    por_nome: dict[str, dict] = {}
    erros: list[str] = []
    for numero, bruta in enumerate(leitor, start=2):
        linha = {(k or "").strip().lower(): (v or "").strip() for k, v in bruta.items()}
        if not any(linha.values()):
            continue
        try:
            nome = linha.get("fornecedor")
            if not nome:
                raise CotacaoInvalida("fornecedor vazio")
            faixa = {
                "quantidade_minima": _num(linha.get("quantidade_minima_faixa"), "quantidade_minima_faixa", 1, 1),
                "preco_unitario": _num(linha.get("preco_unitario"), "preco_unitario", None),
            }
            if faixa["preco_unitario"] is None:
                raise CotacaoInvalida("preco_unitario vazio")
            atual = por_nome.setdefault(nome, {"nome": nome, "faixas": []})
            atual["faixas"].append(faixa)
            for campo in COLUNAS_CSV[3:]:
                if linha.get(campo):
                    atual[campo] = _num(linha[campo], campo)
        except CotacaoInvalida as exc:
            erros.append(f"Linha {numero}: {exc}")
    fornecedores = []
    for bruto in por_nome.values():
        try:
            fornecedores.append(normalizar_fornecedor(bruto))
        except CotacaoInvalida as exc:
            erros.append(str(exc))
    return fornecedores, erros
