"""A calculadora "e se?" — junta todo o motor (formulas, taxas de canal,
despesas fixas) num único ponto de entrada, para o usuário ver o
resultado mudando parâmetros, e para a camada de IA (Fase 3) chamar como
ferramenta sem jamais calcular nada ela mesma.

`calcular` é puro e determinístico: mesma entrada, mesma saída, sempre.
Nenhum valor aqui depende de rede, banco ou modelo de linguagem.
"""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field

from alfred.engine.custos_operacionais import calcular_saldo_real_apos_compras
from alfred.engine.formulas import (
    calcular_estoque_seguranca_estatistico,
    calcular_estoque_seguranca_fallback_pico_demanda,
    calcular_ponto_pedido,
    calcular_quantidade_sugerida,
    escolher_metodo_estoque_seguranca,
)
from alfred.engine.taxas_canal import calcular_taxa_canal


class CalculadoraEntrada(BaseModel):
    """Todo parâmetro editável da calculadora — o equivalente às células
    amarelas da planilha, só que validado e tipado."""

    # Demanda
    demanda_diaria_planejada: Decimal = Field(gt=0)
    dias_de_historico_de_venda: int = Field(ge=0)
    desvio_padrao_demanda_diaria: Decimal = Field(default=Decimal(0), ge=0)
    pico_demanda_diaria: Decimal = Field(default=Decimal(0), ge=0)
    classe_abc: str = Field(default="B", pattern="^[ABC]$")

    # Fornecedor / reposição
    lead_time_dias: Decimal = Field(gt=0)
    lead_time_maximo_dias: Decimal = Field(gt=0)
    ciclo_revisao_dias: Decimal = Field(gt=0)
    estoque_disponivel: Decimal = Field(ge=0)
    multiplo_embalagem: int = Field(default=1, ge=1)
    pedido_minimo_fornecedor_unidades: int = Field(default=1, ge=1)
    custo_unitario_reais: Decimal = Field(gt=0)

    # Canal de venda (opcional — sem isso, não calcula taxa)
    canal: str | None = None
    preco_venda_reais: Decimal | None = None

    # Financeiro (opcional — sem isso, não calcula saldo real)
    saldo_projetado_apos_compras_reais: Decimal | None = None
    despesas_fixas_mensais_reais: Decimal | None = None


class CalculadoraResultado(BaseModel):
    metodo_estoque_seguranca_usado: str
    estoque_seguranca: Decimal
    ponto_pedido: Decimal
    quantidade_sugerida: int
    custo_compra_reais: Decimal
    comissao_canal_percentual: Decimal | None = None
    valor_liquido_por_unidade_reais: Decimal | None = None
    saldo_real_apos_compras_reais: Decimal | None = None
    avisos: list[str] = Field(default_factory=list)


def calcular(entrada: CalculadoraEntrada) -> CalculadoraResultado:
    """Ponto de entrada único da calculadora. Decide o método de estoque
    de segurança, calcula ponto de pedido e quantidade sugerida, e —
    quando os dados opcionais vierem preenchidos — a taxa do canal e o
    saldo financeiro real. Nunca falha por falta de dado opcional: só
    deixa o campo correspondente do resultado vazio."""
    avisos: list[str] = []

    metodo = escolher_metodo_estoque_seguranca(entrada.dias_de_historico_de_venda)
    if metodo == "fallback_pico_demanda":
        avisos.append(
            f"Usado o método de pico de demanda para o estoque de segurança: só há "
            f"{entrada.dias_de_historico_de_venda} dia(s) de histórico de venda "
            "(menos que o mínimo de 30 para o método estatístico)."
        )
        estoque_seguranca = calcular_estoque_seguranca_fallback_pico_demanda(
            pico_demanda_diaria=entrada.pico_demanda_diaria or entrada.demanda_diaria_planejada,
            lead_time_maximo_dias=entrada.lead_time_maximo_dias,
            demanda_diaria_planejada=entrada.demanda_diaria_planejada,
            lead_time_dias=entrada.lead_time_dias,
        )
    else:
        estoque_seguranca = calcular_estoque_seguranca_estatistico(
            desvio_padrao_demanda_diaria=entrada.desvio_padrao_demanda_diaria,
            lead_time_dias=entrada.lead_time_dias,
            classe_abc=entrada.classe_abc,
        )

    ponto_pedido = calcular_ponto_pedido(
        demanda_diaria_planejada=entrada.demanda_diaria_planejada,
        lead_time_dias=entrada.lead_time_dias,
        estoque_seguranca=estoque_seguranca,
    )
    quantidade_sugerida = calcular_quantidade_sugerida(
        demanda_diaria_planejada=entrada.demanda_diaria_planejada,
        lead_time_dias=entrada.lead_time_dias,
        ciclo_revisao_dias=entrada.ciclo_revisao_dias,
        estoque_seguranca=estoque_seguranca,
        estoque_disponivel=entrada.estoque_disponivel,
        multiplo_embalagem=entrada.multiplo_embalagem,
        pedido_minimo_fornecedor_unidades=entrada.pedido_minimo_fornecedor_unidades,
    )
    custo_compra_reais = Decimal(quantidade_sugerida) * entrada.custo_unitario_reais

    comissao_canal_percentual = None
    valor_liquido_por_unidade_reais = None
    if entrada.canal and entrada.preco_venda_reais is not None:
        taxa = calcular_taxa_canal(entrada.canal, entrada.preco_venda_reais)
        comissao_canal_percentual = taxa.comissao_percentual
        valor_liquido_por_unidade_reais = taxa.calcular_valor_liquido(entrada.preco_venda_reais)

    saldo_real_apos_compras_reais = None
    if (
        entrada.saldo_projetado_apos_compras_reais is not None
        and entrada.despesas_fixas_mensais_reais is not None
    ):
        saldo_real_apos_compras_reais = calcular_saldo_real_apos_compras(
            saldo_projetado_apos_compras_reais=entrada.saldo_projetado_apos_compras_reais,
            despesas_fixas_mensais_reais=entrada.despesas_fixas_mensais_reais,
        )

    return CalculadoraResultado(
        metodo_estoque_seguranca_usado=metodo,
        estoque_seguranca=estoque_seguranca,
        ponto_pedido=ponto_pedido,
        quantidade_sugerida=quantidade_sugerida,
        custo_compra_reais=custo_compra_reais,
        comissao_canal_percentual=comissao_canal_percentual,
        valor_liquido_por_unidade_reais=valor_liquido_por_unidade_reais,
        saldo_real_apos_compras_reais=saldo_real_apos_compras_reais,
        avisos=avisos,
    )
