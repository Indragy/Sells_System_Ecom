"""
Testes para a camada de flexibilidade de src/ingest.py: sinônimos de nome de
coluna, números em formato brasileiro (vírgula decimal, "R$"), datas
dd/mm/aaaa e defaults para colunas opcionais ausentes.

Usa planilhas com nomes de coluna do "mundo real" (diferentes do nosso
esquema canônico) para simular exatamente o tipo de arquivo que um cliente
seu exportaria de um ERP ou de uma planilha própria.
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from ingest import SchemaError, carregar_dados  # noqa: E402


def _bytes(texto: str) -> io.BytesIO:
    return io.BytesIO(texto.encode("utf-8"))


VENDAS_MUNDO_REAL = """id_pedido,data_venda,canal,sku,produto,categoria,quantidade,preco_unitario,preco_total,status_pedido
1,15/08/2026,Mercado Livre,SKU001,Fone Bluetooth,Eletronicos,3,89.90,269.70,Entregue
2,16/08/2026,Shopee,SKU001,Fone Bluetooth,Eletronicos,2,92.50,185.00,Entregue
"""

ESTOQUE_MUNDO_REAL = """sku,produto,categoria,estoque_disponivel,deposito
SKU001,Fone Bluetooth,Eletronicos,50,Central
"""

FORNECEDORES_MUNDO_REAL = """sku,produto,categoria,fornecedor,contato_fornecedor,prazo_entrega_dias,pedido_minimo_unidades,preco_custo_unitario,observacoes
SKU001,Fone Bluetooth,Eletronicos,Fornecedor XPTO,contato@xpto.com,20,100,"R$ 55,00",Bom fornecedor
"""


def _carregar_mundo_real():
    return carregar_dados(
        _bytes(VENDAS_MUNDO_REAL),
        _bytes(ESTOQUE_MUNDO_REAL),
        _bytes(FORNECEDORES_MUNDO_REAL),
    )


def test_sinonimos_de_coluna_sao_reconhecidos_sem_erro():
    dados = _carregar_mundo_real()

    assert list(dados.vendas["sku"]) == ["SKU001", "SKU001"]
    assert dados.estoque.loc[0, "estoque_atual"] == 50
    assert dados.fornecedores.loc[0, "lead_time_dias"] == 20
    assert dados.fornecedores.loc[0, "quantidade_minima_pedido"] == 100


def test_numero_formato_brasileiro_com_cifrao_e_convertido_corretamente():
    dados = _carregar_mundo_real()
    assert dados.fornecedores.loc[0, "custo_unitario"] == pytest.approx(55.0)


def test_data_dd_mm_aaaa_nao_e_confundida_com_mes_15():
    dados = _carregar_mundo_real()
    # 15/08/2026 deve virar 15 de agosto, não uma data inválida interpretada como mês 15.
    primeira_data = dados.vendas["data"].iloc[0]
    assert primeira_data.day == 15
    assert primeira_data.month == 8
    assert primeira_data.year == 2026


def test_colunas_opcionais_ausentes_recebem_valor_padrao():
    dados = _carregar_mundo_real()

    assert dados.estoque.loc[0, "estoque_minimo"] == 0
    assert bool(dados.fornecedores.loc[0, "ativo"]) is True


def test_avisos_relatam_todos_os_mapeamentos_e_defaults_aplicados():
    dados = _carregar_mundo_real()

    texto_avisos = " ".join(dados.avisos)
    assert "data_venda" in texto_avisos
    assert "estoque_disponivel" in texto_avisos
    assert "prazo_entrega_dias" in texto_avisos
    assert "preco_custo_unitario" in texto_avisos
    assert "ativo" in texto_avisos


def test_datas_iso_ano_primeiro_com_dia_ambiguo_nao_quebram_nem_trocam_dia_e_mes():
    # Regressão: um pd.to_datetime(dayfirst=True) ingênuo tenta inferir um único
    # formato para a coluna inteira e quebra (ou pior, troca dia/mês em
    # silêncio) quando datas ano-primeiro "ambíguas" (dia <= 12) aparecem,
    # como "2026-05-03". Datas ano-primeiro nunca são ambíguas de verdade.
    vendas = """data,sku,canal,quantidade,preco_unitario
2026-05-03,SKU001,Mercado Livre,3,89.90
2026-05-13,SKU001,Shopee,2,92.50
2026-05-25,SKU001,Mercado Livre,1,90.00
"""
    dados = carregar_dados(_bytes(vendas), _bytes(ESTOQUE_MUNDO_REAL), _bytes(FORNECEDORES_MUNDO_REAL))

    primeira_data = dados.vendas["data"].iloc[0]
    assert primeira_data.year == 2026
    assert primeira_data.month == 5  # maio, não trocado para dia 5
    assert primeira_data.day == 3


def test_pedidos_cancelados_e_devolvidos_sao_excluidos_do_faturamento():
    # Regressão: sem filtro de status, o sistema somava TODA linha de
    # vendas.csv no faturamento e na velocidade de venda, inclusive pedidos
    # Cancelado/Devolvido — inflando os dois números. Só Entregue/Em Trânsito
    # devem contar como venda de verdade.
    vendas_com_status = """data,sku,canal,quantidade,preco_unitario,status_pedido
2026-08-01,SKU001,Mercado Livre,10,100.00,Entregue
2026-08-05,SKU001,Mercado Livre,5,100.00,Em Transito
2026-08-10,SKU001,Mercado Livre,20,100.00,Cancelado
2026-08-15,SKU001,Mercado Livre,8,100.00,Devolvido
"""
    dados = carregar_dados(_bytes(vendas_com_status), _bytes(ESTOQUE_MUNDO_REAL), _bytes(FORNECEDORES_MUNDO_REAL))

    assert len(dados.vendas) == 2  # só as linhas Entregue e Em Trânsito sobrevivem
    faturamento = (dados.vendas["quantidade"] * dados.vendas["preco_unitario"]).sum()
    assert faturamento == pytest.approx(1500.0)  # 10*100 + 5*100, não 4.300 (com Cancelado/Devolvido)

    texto_avisos = " ".join(dados.avisos)
    assert "Cancelado" in texto_avisos
    assert "Devolvido" in texto_avisos


def test_vendas_sem_coluna_de_status_continua_somando_tudo_como_antes():
    # Planilhas sem informação de status (como o dataset fictício do projeto)
    # não sofrem nenhum filtro — comportamento anterior preservado.
    dados = _carregar_mundo_real()
    assert len(dados.vendas) == 2  # as 2 linhas de VENDAS_MUNDO_REAL, nenhuma excluída


def test_coluna_realmente_ausente_sem_sinonimo_ainda_e_erro():
    # "canal" não tem como ser inferido se a planilha simplesmente não o traz
    # de nenhuma forma reconhecida — isso continua sendo um erro de schema,
    # nunca um valor inventado.
    vendas_sem_canal = """data_venda,sku,produto,quantidade,preco_unitario
15/08/2026,SKU001,Fone Bluetooth,3,89.90
"""
    with pytest.raises(SchemaError):
        carregar_dados(_bytes(vendas_sem_canal), _bytes(ESTOQUE_MUNDO_REAL), _bytes(FORNECEDORES_MUNDO_REAL))
