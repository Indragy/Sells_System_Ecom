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

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from ingest import SchemaError, carregar_dados, extrair_arquivos_zip  # noqa: E402


def _bytes(texto: str) -> io.BytesIO:
    return io.BytesIO(texto.encode("utf-8"))


def _bytes_com_nome(texto: str, nome: str) -> io.BytesIO:
    """Como `_bytes`, mas com `.name` setado — é assim que api/index.py entrega
    um upload em memória para ingest._ler_planilha decidir csv vs Excel."""
    buffer = io.BytesIO(texto.encode("utf-8"))
    buffer.name = nome
    return buffer


def _csv_para_xlsx_bytes(texto_csv: str) -> bytes:
    """Converte um CSV de teste (string) para os bytes reais de um .xlsx,
    usando o mesmo pandas/openpyxl que o servidor usa para ler — evita
    depender de um arquivo .xlsx fixo versionado no repo."""
    import pandas as pd

    df = pd.read_csv(io.StringIO(texto_csv))
    buffer = io.BytesIO()
    df.to_excel(buffer, index=False)
    return buffer.getvalue()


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

    # estoque_minimo ausente vira NA, não 0 (Fase 1, item 5): 0 é uma decisão
    # do usuário, NA é "não informado" e aciona o cálculo estatístico em
    # analysis.analisar_skus — ver test_analysis.py para esse comportamento.
    assert dados.estoque.loc[0, "estoque_minimo"] is pd.NA
    assert bool(dados.fornecedores.loc[0, "ativo"]) is True
    # lead_time_maximo_dias ausente copia lead_time_dias da própria linha (20).
    assert dados.fornecedores.loc[0, "lead_time_maximo_dias"] == 20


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


def test_sku_so_em_vendas_sem_linha_no_estoque_gera_aviso():
    # Bug real: analysis.analisar_skus percorre o estoque, não as vendas —
    # um SKU que só existe em vendas.csv ficava de fora de TODA a análise
    # (cobertura, sugestão de compra) sem nenhum erro nem aviso, quebrando o
    # princípio deste módulo de sempre reportar o que foi descartado.
    vendas_com_sku_fantasma = """id_pedido,data_venda,canal,sku,produto,categoria,quantidade,preco_unitario,preco_total,status_pedido
1,15/08/2026,Mercado Livre,SKU001,Fone Bluetooth,Eletronicos,3,89.90,269.70,Entregue
2,16/08/2026,Shopee,SKU999,Produto Descontinuado,Eletronicos,1,10.00,10.00,Entregue
"""
    dados = carregar_dados(
        _bytes(vendas_com_sku_fantasma), _bytes(ESTOQUE_MUNDO_REAL), _bytes(FORNECEDORES_MUNDO_REAL)
    )
    assert any("SKU999" in aviso and "estoque.csv" in aviso for aviso in dados.avisos)


def test_coluna_realmente_ausente_sem_sinonimo_ainda_e_erro():
    # "canal" não tem como ser inferido se a planilha simplesmente não o traz
    # de nenhuma forma reconhecida — isso continua sendo um erro de schema,
    # nunca um valor inventado.
    vendas_sem_canal = """data_venda,sku,produto,quantidade,preco_unitario
15/08/2026,SKU001,Fone Bluetooth,3,89.90
"""
    with pytest.raises(SchemaError):
        carregar_dados(_bytes(vendas_sem_canal), _bytes(ESTOQUE_MUNDO_REAL), _bytes(FORNECEDORES_MUNDO_REAL))


def test_le_planilha_xlsx_igual_a_csv():
    # As 3 planilhas em Excel (.xlsx) em vez de .csv devem dar exatamente o
    # mesmo resultado — só a leitura bruta muda, a tolerância de sinônimo/
    # formato continua idêntica (mesmo conteúdo de VENDAS/ESTOQUE/
    # FORNECEDORES_MUNDO_REAL, só que como .xlsx).
    vendas_xlsx = io.BytesIO(_csv_para_xlsx_bytes(VENDAS_MUNDO_REAL))
    vendas_xlsx.name = "vendas.xlsx"
    estoque_xlsx = io.BytesIO(_csv_para_xlsx_bytes(ESTOQUE_MUNDO_REAL))
    estoque_xlsx.name = "estoque.xls"
    fornecedores_csv = _bytes_com_nome(FORNECEDORES_MUNDO_REAL, "fornecedores.csv")

    dados = carregar_dados(vendas_xlsx, estoque_xlsx, fornecedores_csv)

    assert len(dados.vendas) == 2
    assert dados.estoque.iloc[0]["estoque_atual"] == 50
    assert dados.fornecedores.iloc[0]["fornecedor"] == "Fornecedor XPTO"


def _zip_com(arquivos: dict[str, str]) -> bytes:
    import zipfile

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        for nome, conteudo in arquivos.items():
            zf.writestr(nome, conteudo)
    return buffer.getvalue()


def test_extrair_zip_pega_so_as_planilhas_e_ignora_lixo():
    dados_zip = _zip_com(
        {
            "vendas.csv": VENDAS_MUNDO_REAL,
            "estoque.csv": ESTOQUE_MUNDO_REAL,
            "fornecedores.csv": FORNECEDORES_MUNDO_REAL,
            "__MACOSX/._vendas.csv": "lixo",
            ".DS_Store": "lixo",
            "leia-me.txt": "isso não é uma planilha",
        }
    )

    extraidos = extrair_arquivos_zip(dados_zip, limite_bytes_por_arquivo=2 * 1024 * 1024)

    assert set(extraidos.keys()) == {"vendas.csv", "estoque.csv", "fornecedores.csv"}
    assert extraidos["vendas.csv"] == VENDAS_MUNDO_REAL.encode("utf-8")


def test_extrair_zip_ignora_subpasta_e_usa_so_o_nome_do_arquivo():
    dados_zip = _zip_com({"planilhas/vendas.csv": VENDAS_MUNDO_REAL})
    extraidos = extrair_arquivos_zip(dados_zip, limite_bytes_por_arquivo=2 * 1024 * 1024)
    assert list(extraidos.keys()) == ["vendas.csv"]


def test_extrair_zip_membro_acima_do_limite_e_erro():
    dados_zip = _zip_com({"vendas.csv": VENDAS_MUNDO_REAL})
    with pytest.raises(SchemaError):
        extrair_arquivos_zip(dados_zip, limite_bytes_por_arquivo=10)  # 10 bytes, bem menor que o csv


def test_extrair_zip_corrompido_e_erro_claro():
    with pytest.raises(SchemaError):
        extrair_arquivos_zip(b"isso nao e um zip de verdade", limite_bytes_por_arquivo=2 * 1024 * 1024)


def test_zip_com_as_3_planilhas_carrega_igual_aos_csvs_soltos():
    # Ponta a ponta: um único .zip com as 3 planilhas dentro produz o mesmo
    # resultado que anexar os 3 .csv separadamente.
    dados_zip = _zip_com(
        {
            "vendas.csv": VENDAS_MUNDO_REAL,
            "estoque.csv": ESTOQUE_MUNDO_REAL,
            "fornecedores.csv": FORNECEDORES_MUNDO_REAL,
        }
    )
    extraidos = extrair_arquivos_zip(dados_zip, limite_bytes_por_arquivo=2 * 1024 * 1024)

    def _buffer(nome):
        b = io.BytesIO(extraidos[nome])
        b.name = nome
        return b

    dados = carregar_dados(_buffer("vendas.csv"), _buffer("estoque.csv"), _buffer("fornecedores.csv"))
    assert len(dados.vendas) == 2
    assert dados.estoque.iloc[0]["sku"] == "SKU001"


def test_identifica_planilha_por_conteudo_quando_nome_nao_ajuda():
    # Nomes totalmente genéricos — a única pista é o conteúdo (colunas).
    from ingest import identificar_planilha_por_conteudo

    assert identificar_planilha_por_conteudo("Planilha1.csv", VENDAS_MUNDO_REAL.encode("utf-8")) == "vendas"
    assert identificar_planilha_por_conteudo("dados.csv", ESTOQUE_MUNDO_REAL.encode("utf-8")) == "estoque"
    assert (
        identificar_planilha_por_conteudo("export_final.csv", FORNECEDORES_MUNDO_REAL.encode("utf-8"))
        == "fornecedores"
    )


def test_identifica_planilha_por_conteudo_funciona_tambem_em_xlsx():
    from ingest import identificar_planilha_por_conteudo

    xlsx_bytes = _csv_para_xlsx_bytes(VENDAS_MUNDO_REAL)
    assert identificar_planilha_por_conteudo("relatorio.xlsx", xlsx_bytes) == "vendas"


def test_identificar_por_conteudo_nao_arrisca_em_arquivo_sem_relacao():
    from ingest import identificar_planilha_por_conteudo

    lixo = "coluna_a,coluna_b\n1,2\n3,4\n"
    assert identificar_planilha_por_conteudo("qualquer.csv", lixo.encode("utf-8")) is None


def test_identificar_por_conteudo_nao_quebra_com_arquivo_ilegivel():
    from ingest import identificar_planilha_por_conteudo

    assert identificar_planilha_por_conteudo("foto.csv", b"\x89PNG\r\n\x1a\n binario qualquer") is None


# ---------------------------------------------------------------------------
# Fase 1, itens 3+4: canais configuráveis e validação linha a linha — uma
# linha com dado inválido não derruba mais o arquivo inteiro.
# ---------------------------------------------------------------------------

VENDAS_BASE = """data,sku,canal,quantidade,preco_unitario
01/09/2026,SKU001,Mercado Livre,3,89.90
02/09/2026,SKU001,Shopee,2,92.50
"""

ESTOQUE_BASE = """sku,produto,estoque_atual,estoque_minimo,deposito
SKU001,Fone Bluetooth,50,5,Central
"""

FORNECEDORES_BASE = """sku,fornecedor,lead_time_dias,quantidade_minima_pedido,custo_unitario,ativo
SKU001,Fornecedor XPTO,20,100,55.00,true
"""


def test_tiktok_shop_e_amazon_sao_canais_nativamente_aceitos():
    vendas = """data,sku,canal,quantidade,preco_unitario
01/09/2026,SKU001,TikTok Shop,1,80.00
02/09/2026,SKU001,Amazon,1,85.00
"""
    dados = carregar_dados(_bytes(vendas), _bytes(ESTOQUE_BASE), _bytes(FORNECEDORES_BASE))
    assert sorted(dados.vendas["canal"].unique()) == ["Amazon", "TikTok Shop"]
    assert dados.linhas_rejeitadas == []


def test_canal_desconhecido_vira_rejeicao_por_linha_sem_derrubar_o_arquivo():
    vendas = """data,sku,canal,quantidade,preco_unitario
01/09/2026,SKU001,Mercado Livre,3,89.90
02/09/2026,SKU001,Magalu,2,92.50
"""
    dados = carregar_dados(_bytes(vendas), _bytes(ESTOQUE_BASE), _bytes(FORNECEDORES_BASE))

    # a linha válida (Mercado Livre) continua presente
    assert len(dados.vendas) == 1
    assert dados.vendas.iloc[0]["canal"] == "Mercado Livre"

    # a linha inválida (canal desconhecido) foi removida e descrita na rejeição
    rejeicoes_canal = [r for r in dados.linhas_rejeitadas if "canal desconhecido" in r["motivo"]]
    assert len(rejeicoes_canal) == 1
    assert rejeicoes_canal[0]["planilha"] == "vendas.csv"
    assert rejeicoes_canal[0]["linha"] == 3  # cabeçalho=1, 1ª linha de dado=2, 2ª=3
    assert "Magalu" in rejeicoes_canal[0]["motivo"]


def test_canal_extra_configurado_via_env_var_e_aceito(monkeypatch):
    monkeypatch.setenv("CANAIS_VALIDOS_EXTRA", "Magalu, Americanas")
    vendas = """data,sku,canal,quantidade,preco_unitario
01/09/2026,SKU001,Magalu,2,92.50
"""
    dados = carregar_dados(_bytes(vendas), _bytes(ESTOQUE_BASE), _bytes(FORNECEDORES_BASE))
    assert len(dados.vendas) == 1
    assert dados.linhas_rejeitadas == []


def test_quantidade_e_preco_negativos_viram_rejeicao_por_linha():
    vendas = """data,sku,canal,quantidade,preco_unitario
01/09/2026,SKU001,Mercado Livre,3,89.90
02/09/2026,SKU001,Shopee,-1,92.50
03/09/2026,SKU001,Shopee,2,-10.00
"""
    dados = carregar_dados(_bytes(vendas), _bytes(ESTOQUE_BASE), _bytes(FORNECEDORES_BASE))

    assert len(dados.vendas) == 1
    motivos = [r["motivo"] for r in dados.linhas_rejeitadas]
    assert any("quantidade negativa" in m for m in motivos)
    assert any("preco_unitario negativo" in m for m in motivos)
    # O motivo vai para o relatório de rejeições: o número aparece legível
    # ("-10.0"), nunca a representação interna do numpy ("np.float64(-10.0)").
    assert "preco_unitario negativo: -10.0" in motivos
    assert not any("np." in m for m in motivos)


def test_mesmo_sku_em_depositos_diferentes_soma_o_estoque():
    # Auditoria 05/11/2026: a regra antiga ficava só com a 1ª linha (50) e
    # descartava a da Filial — o estoque real deste SKU é 50 + 999.
    estoque = """sku,produto,estoque_atual,estoque_minimo,deposito
SKU001,Fone Bluetooth,50,5,Central
SKU001,Fone Bluetooth (duplicado),999,0,Filial
"""
    dados = carregar_dados(_bytes(VENDAS_BASE), _bytes(estoque), _bytes(FORNECEDORES_BASE))

    assert len(dados.estoque) == 1
    linha = dados.estoque.iloc[0]
    assert linha["estoque_atual"] == 1049
    assert linha["estoque_por_deposito"] == {"Central": 50, "Filial": 999}
    assert dados.linhas_rejeitadas == []


def test_sku_repetido_no_mesmo_deposito_mantem_a_primeira_e_rejeita_a_segunda():
    estoque = """sku,produto,estoque_atual,estoque_minimo,deposito
SKU001,Fone Bluetooth,50,5,Central
SKU001,Fone Bluetooth (duplicado),999,0,Central
"""
    dados = carregar_dados(_bytes(VENDAS_BASE), _bytes(estoque), _bytes(FORNECEDORES_BASE))

    assert dados.estoque.iloc[0]["estoque_atual"] == 50
    rejeicoes_sku = [r for r in dados.linhas_rejeitadas if "repetido no mesmo depósito" in r["motivo"]]
    assert len(rejeicoes_sku) == 1
    assert rejeicoes_sku[0]["planilha"] == "estoque.csv"


def test_estoque_atual_negativo_vale_zero_com_aviso_e_o_sku_continua_no_plano():
    # Auditoria independente de 10/11/2026: estoque negativo (ERP que vendeu
    # acima do estoque) fazia o SKU sumir do plano justamente quando falta.
    estoque = """sku,produto,estoque_atual,estoque_minimo,deposito
SKU001,Fone Bluetooth,50,5,Central
SKU002,Outro Produto,-10,0,Central
"""
    fornecedores = """sku,fornecedor,lead_time_dias,quantidade_minima_pedido,custo_unitario,ativo
SKU001,Fornecedor XPTO,20,100,55.00,true
SKU002,Fornecedor XPTO,20,100,10.00,true
"""
    dados = carregar_dados(_bytes(VENDAS_BASE), _bytes(estoque), _bytes(fornecedores))

    assert list(dados.estoque["sku"]) == ["SKU001", "SKU002"]
    linha = dados.estoque.set_index("sku").loc["SKU002"]
    assert linha["estoque_atual"] == 0 and linha["estoque_negativo_informado"] == -10
    assert any("SKU002" in a and "negativo" in a for a in dados.avisos)
    assert not dados.linhas_rejeitadas


def test_estoque_negativo_gera_alerta_no_sku():
    from analysis import analisar_skus

    estoque = "sku,produto,estoque_atual,estoque_minimo,deposito\nSKU001,Fone Bluetooth,-10,0,Central\n"
    fornecedores = (
        "sku,fornecedor,lead_time_dias,quantidade_minima_pedido,custo_unitario,ativo\n"
        "SKU001,Fornecedor XPTO,20,1,55.00,true\n"
    )
    dados = carregar_dados(_bytes(VENDAS_BASE), _bytes(estoque), _bytes(fornecedores))
    x = analisar_skus(dados.vendas, dados.estoque, dados.fornecedores).resumo.iloc[0]
    assert any("negativo" in a for a in x["alertas"])


def test_sem_nenhuma_linha_invalida_relatorio_de_rejeicoes_fica_vazio():
    dados = carregar_dados(_bytes(VENDAS_BASE), _bytes(ESTOQUE_BASE), _bytes(FORNECEDORES_BASE))
    assert dados.linhas_rejeitadas == []


# ---------------------------------------------------------------------------
# Fase 2, item 1.10: categoria opcional em estoque.csv
# ---------------------------------------------------------------------------
def test_categoria_ausente_recebe_valor_padrao_com_aviso():
    dados = carregar_dados(_bytes(VENDAS_BASE), _bytes(ESTOQUE_BASE), _bytes(FORNECEDORES_BASE))
    assert dados.estoque.loc[0, "categoria"] == "Sem categoria"
    assert any("categoria" in aviso for aviso in dados.avisos)


def test_categoria_informada_e_preservada():
    estoque = """sku,produto,estoque_atual,estoque_minimo,deposito,categoria
SKU001,Fone Bluetooth,50,5,Central,Eletronicos
"""
    dados = carregar_dados(_bytes(VENDAS_BASE), _bytes(estoque), _bytes(FORNECEDORES_BASE))
    assert dados.estoque.loc[0, "categoria"] == "Eletronicos"


def test_categoria_por_sinonimo_departamento_e_reconhecida():
    estoque = """sku,produto,estoque_atual,estoque_minimo,deposito,departamento
SKU001,Fone Bluetooth,50,5,Central,Eletronicos
"""
    dados = carregar_dados(_bytes(VENDAS_BASE), _bytes(estoque), _bytes(FORNECEDORES_BASE))
    assert dados.estoque.loc[0, "categoria"] == "Eletronicos"


# ---------------------------------------------------------------------------
# Fase 2, item 1.10: em_promocao opcional em vendas.csv
# ---------------------------------------------------------------------------
def test_em_promocao_ausente_nao_aparece_no_dataframe():
    dados = carregar_dados(_bytes(VENDAS_BASE), _bytes(ESTOQUE_BASE), _bytes(FORNECEDORES_BASE))
    assert "em_promocao" not in dados.vendas.columns


def test_em_promocao_com_valores_sim_nao_e_convertida_para_booleano():
    vendas = """data,sku,canal,quantidade,preco_unitario,em_promocao
01/09/2026,SKU001,Mercado Livre,3,89.90,sim
02/09/2026,SKU001,Shopee,2,92.50,nao
"""
    dados = carregar_dados(_bytes(vendas), _bytes(ESTOQUE_BASE), _bytes(FORNECEDORES_BASE))
    assert dados.vendas["em_promocao"].tolist() == [True, False]
    assert dados.vendas["em_promocao"].dtype == bool


def test_em_promocao_valor_invalido_e_descartada_sem_derrubar_o_upload():
    vendas = """data,sku,canal,quantidade,preco_unitario,em_promocao
01/09/2026,SKU001,Mercado Livre,3,89.90,talvez
"""
    dados = carregar_dados(_bytes(vendas), _bytes(ESTOQUE_BASE), _bytes(FORNECEDORES_BASE))
    assert "em_promocao" not in dados.vendas.columns
    assert len(dados.vendas) == 1  # linha continua processada, só a coluna é descartada
    assert any("em_promocao" in aviso for aviso in dados.avisos)


def test_csv_em_cp1252_do_excel_brasileiro_e_lido_sem_erro():
    # Excel no Windows em português salva CSV em cp1252, não UTF-8.
    estoque = "sku,produto,estoque_atual,estoque_minimo,deposito\nSKU001,Fone Bluetooth Ação,50,5,Depósito Central\n"
    buffer = io.BytesIO(estoque.encode("cp1252"))
    buffer.name = "estoque.csv"
    dados = carregar_dados(_bytes(VENDAS_BASE), buffer, _bytes(FORNECEDORES_BASE))
    assert dados.estoque.iloc[0]["produto"] == "Fone Bluetooth Ação"


@pytest.mark.parametrize(
    "conteudo, nome",
    [
        (b"\x00\xff\xfe lixo binario \x81\x8d", "vendas.csv"),
        (b"", "vendas.csv"),
        (b"isto nao e um xlsx", "vendas.xlsx"),
    ],
)
def test_arquivo_corrompido_ou_vazio_vira_schema_error_e_nunca_excecao_crua(conteudo, nome):
    buffer = io.BytesIO(conteudo)
    buffer.name = nome
    with pytest.raises(SchemaError):
        carregar_dados(buffer, _bytes(ESTOQUE_BASE), _bytes(FORNECEDORES_BASE))
