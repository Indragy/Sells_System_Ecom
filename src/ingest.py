"""
Ingestão e validação das 3 planilhas de entrada (vendas, estoque, fornecedores).

Responsabilidade deste módulo: ler os CSVs com pandas, tolerar variações comuns
de formato do mundo real (nomes de coluna diferentes, números em formato
brasileiro com vírgula decimal, datas dd/mm/aaaa, booleanos em português),
garantir que as colunas obrigatórias existem, converter tipos e devolver
DataFrames limpos. Nenhuma regra de negócio (cálculo de velocidade, cobertura,
sugestão de compra etc.) vive aqui — isso é responsabilidade de `analysis.py`.

IMPORTANTE: esta flexibilidade é só sobre COMO os dados chegam (nomes de
coluna, formatação), nunca sobre O QUE eles significam. Nenhum valor
numérico de negócio (preço, custo, quantidade) é inventado ou estimado —
quando uma coluna realmente não existe e não tem um padrão seguro (ex.: um
booleano "ativo" que, por convenção, default para True), o erro de schema
continua sendo levantado normalmente. Todo mapeamento/suposição feito é
reportado em `avisos`, para o usuário sempre saber o que foi assumido.
"""

from __future__ import annotations

import io
import os
import re
import unicodedata
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd


class SchemaError(Exception):
    """Levantado quando uma planilha não tem as colunas/tipos esperados."""


_EXTENSOES_EXCEL = {".xlsx", ".xls"}
_EXTENSOES_TABELA = _EXTENSOES_EXCEL | {".csv"}


def _nome_para_mensagem(caminho, rotulo: str) -> str:
    """Nome que aparece nas mensagens ao usuário: o nome REAL do arquivo que
    ele enviou (ex.: '01_vendas_marketplaces.xlsx'), não um nome fixo como
    'vendas.csv' — citar um arquivo que ele não mandou confunde."""
    nome = getattr(caminho, "name", None)
    if not nome and isinstance(caminho, (str, os.PathLike)):
        nome = os.fspath(caminho)
    nome = Path(str(nome)).name if nome else ""
    return nome or f"{rotulo}.csv"


_SEPARADORES = (",", ";", "\t", "|")
_MAX_LINHAS_PROCURA_CABECALHO = 30

# Item 8 (segurança): o conteúdo tem de ser do tipo que o nome diz, e cada
# planilha tem teto de linhas (20 MB de vendas dão ~300 mil linhas).
MAX_LINHAS_PLANILHA = int(os.environ.get("ALFRED_MAX_LINHAS_PLANILHA", "500000"))
_ASSINATURA_ZIP = b"PK\x03\x04"  # .xlsx é um zip
_ASSINATURA_OLE = bytes.fromhex("D0CF11E0A1B11AE1")  # .xls antigo


def _conferir_tipo(dados: bytes, sufixo: str, nome_planilha: str) -> None:
    """Recusa arquivo cujo conteúdo não bate com a extensão (ex.: executável
    renomeado para .xlsx) ANTES de entregar os bytes a um leitor."""
    if sufixo == ".xlsx" and not dados.startswith(_ASSINATURA_ZIP):
        raise SchemaError(f"{nome_planilha}: o arquivo não é um .xlsx de verdade (conteúdo de outro tipo).")
    if sufixo == ".xls" and not dados.startswith((_ASSINATURA_OLE, _ASSINATURA_ZIP)):
        raise SchemaError(f"{nome_planilha}: o arquivo não é um .xls de verdade (conteúdo de outro tipo).")
    if sufixo not in _EXTENSOES_EXCEL and b"\x00" in dados[:65536]:
        raise SchemaError(f"{nome_planilha}: o arquivo não é um CSV de texto (tem conteúdo binário).")


def _conferir_linhas(df: pd.DataFrame, nome_planilha: str) -> pd.DataFrame:
    if len(df) > MAX_LINHAS_PLANILHA:
        raise SchemaError(
            f"{nome_planilha}: {len(df):,} linhas, acima do limite de {MAX_LINHAS_PLANILHA:,}. "
            "Envie só os últimos meses.".replace(",", ".")
        )
    return df


def _nomes_de_coluna_conhecidos() -> set[str]:
    conhecidos: set[str] = set()
    for sinonimos in (SINONIMOS_VENDAS, SINONIMOS_ESTOQUE, SINONIMOS_FORNECEDORES):
        for canonico, variantes in sinonimos.items():
            conhecidos.add(canonico)
            conhecidos.update(variantes)
    return conhecidos


def _pontuar_cabecalho(celulas, conhecidos: set[str]) -> int:
    return sum(1 for c in celulas if _normalizar_nome(str(c).strip().strip('"').strip("'")) in conhecidos)


def _bytes_do_arquivo(caminho) -> bytes:
    if hasattr(caminho, "read"):
        if hasattr(caminho, "seek"):
            caminho.seek(0)
        dados = caminho.read()
        return dados.encode("utf-8") if isinstance(dados, str) else dados
    return Path(caminho).read_bytes()


def _decodificar(dados: bytes, nome_planilha: str) -> str:
    # Excel no Windows em português salva CSV em cp1252 (Latin-1), não UTF-8:
    # tenta UTF-8 primeiro e, se falhar, cp1252 — nunca derruba o upload por
    # causa de um "ç" ou "ã".
    for codificacao in ("utf-8-sig", "cp1252"):
        try:
            return dados.decode(codificacao)
        except UnicodeDecodeError:
            continue
    raise SchemaError(
        f"{nome_planilha}: não consegui ler o texto do arquivo (codificação desconhecida) — "
        "salve a planilha novamente como CSV UTF-8 e envie de novo."
    )


def _achar_cabecalho_csv(linhas: list[str]) -> tuple[int, str]:
    """Procura, nas primeiras linhas, a que tem mais nomes de coluna conhecidos
    (cabeçalho) e o separador que a divide melhor. Planilha exportada com
    título ("Relatório de vendas - Loja X") e linha em branco antes do
    cabeçalho é comum; o separador ";" é o padrão do Excel em português."""
    conhecidos = _nomes_de_coluna_conhecidos()
    melhor = (0, 0, ",")  # (pontos, índice da linha, separador)
    for indice, texto in enumerate(linhas[:_MAX_LINHAS_PROCURA_CABECALHO]):
        for sep in _SEPARADORES:
            pontos = _pontuar_cabecalho(texto.split(sep), conhecidos)
            if pontos > melhor[0]:
                melhor = (pontos, indice, sep)
    if melhor[0] >= 2:
        return melhor[1], melhor[2]
    primeira = next((t for t in linhas if t.strip()), "")
    sep = max(_SEPARADORES, key=lambda c: primeira.count(c)) if primeira else ","
    return 0, sep if primeira.count(sep) else ","


def _limpar_tabela(df: pd.DataFrame, linha_cabecalho: int, nome_planilha: str) -> pd.DataFrame:
    """Numera as linhas pelo arquivo (cabeçalho em `linha_cabecalho`, contando
    de 1), remove linhas totalmente vazias e colunas sem nome e sem dado."""
    df = df.copy()
    df[COLUNA_LINHA] = range(linha_cabecalho + 1, linha_cabecalho + 1 + len(df))
    dados = df.drop(columns=[COLUNA_LINHA])
    vazias = dados.isna().all(axis=1)
    df = df.loc[~vazias].reset_index(drop=True)
    sem_nome = [c for c in df.columns if str(c).startswith("Unnamed:") and df[c].isna().all()]
    df = df.drop(columns=sem_nome)
    avisos = []
    if linha_cabecalho > 1:
        avisos.append(
            f"{nome_planilha}: cabeçalho encontrado na linha {linha_cabecalho} — as linhas acima dele "
            "(título, observações) foram ignoradas."
        )
    df.attrs["avisos_leitura"] = avisos
    return df


def _ler_planilha(caminho, nome_planilha: str) -> pd.DataFrame:
    """Lê `caminho` (um path de arquivo real, ou um buffer em memória com o
    atributo `.name` setado para o nome original do upload) como .csv ou
    Excel (.xlsx/.xls), decidindo pela extensão do nome do arquivo.

    Acha sozinho a linha do cabeçalho (planilha com título em cima) e o
    separador do CSV ("," ou ";" do Excel brasileiro, tab ou "|"). Grava em
    `_linha` o número de cada linha NO ARQUIVO, como aparece no Excel, para
    que toda rejeição aponte a linha certa.
    """
    nome_arquivo = getattr(caminho, "name", None) or str(caminho)
    sufixo = Path(nome_arquivo).suffix.lower()
    dados_brutos = _bytes_do_arquivo(caminho)
    _conferir_tipo(dados_brutos, sufixo, nome_planilha)
    if sufixo in _EXTENSOES_EXCEL:
        try:
            bruto = pd.read_excel(io.BytesIO(dados_brutos), header=None)
        except ImportError as exc:
            raise SchemaError(
                f"{nome_planilha}: para ler arquivos Excel (.xlsx/.xls) é necessário o pacote "
                "'openpyxl' instalado no servidor."
            ) from exc
        except Exception as exc:  # arquivo corrompido, protegido por senha, extensão trocada etc.
            raise SchemaError(
                f"{nome_planilha}: não consegui abrir o arquivo como planilha Excel — ele pode estar "
                "corrompido, protegido por senha ou não ser realmente um .xlsx/.xls."
            ) from exc
        if bruto.empty:
            raise SchemaError(f"{nome_planilha}: a planilha está vazia.")
        conhecidos = _nomes_de_coluna_conhecidos()
        topo = bruto.head(_MAX_LINHAS_PROCURA_CABECALHO)
        pontos = [
            _pontuar_cabecalho([c for c in linha if pd.notna(c)], conhecidos) for linha in topo.itertuples(index=False)
        ]
        indice = max(range(len(pontos)), key=lambda k: (pontos[k], -k)) if max(pontos) >= 2 else 0
        colunas = [str(c).strip() if pd.notna(c) else f"Unnamed: {k}" for k, c in enumerate(bruto.iloc[indice])]
        df = pd.DataFrame(bruto.iloc[indice + 1 :].values, columns=colunas).infer_objects()
        # Com header=None o pandas mantém as linhas vazias do topo: o
        # índice + 1 é a linha do cabeçalho na contagem do Excel.
        return _conferir_linhas(_limpar_tabela(df, indice + 1, nome_planilha), nome_planilha)

    texto = _decodificar(dados_brutos, nome_planilha)
    if not texto.strip():
        raise SchemaError(f"{nome_planilha}: o arquivo está vazio.")
    linhas = texto.splitlines()
    indice, sep = _achar_cabecalho_csv(linhas)
    try:
        df = pd.read_csv(io.StringIO("\n".join(linhas[indice:])), sep=sep, skip_blank_lines=False)
    except pd.errors.EmptyDataError as exc:
        raise SchemaError(f"{nome_planilha}: o arquivo está vazio.") from exc
    except (pd.errors.ParserError, ValueError) as exc:
        raise SchemaError(
            f"{nome_planilha}: não consegui ler o arquivo como CSV — verifique se ele é uma planilha "
            "separada por vírgula ou ponto e vírgula e não um arquivo de outro tipo."
        ) from exc
    return _conferir_linhas(_limpar_tabela(df, indice + 1, nome_planilha), nome_planilha)


MAX_PLANILHAS_NO_ZIP = 10


def extrair_arquivos_zip(
    dados: bytes, limite_bytes_por_arquivo: int, limite_bytes_total: int | None = None
) -> dict[str, bytes]:
    """Abre um .zip enviado pelo usuário e devolve {nome_em_minusculo: bytes}
    só dos membros que parecem ser planilhas (.csv/.xlsx/.xls) — ignora pastas,
    lixo de sistema (__MACOSX/, arquivos começando com "." ou "_") e qualquer
    outra extensão, silenciosamente (o zip pode ter vindo direto de um export
    do Windows/macOS com esses arquivos extras).

    O tamanho de cada membro é checado ANTES de descompactar (usa o tamanho
    já gravado no cabeçalho do zip) para nunca descompactar algo maior que o
    limite só para descobrir que estourou — proteção simples contra zip bomb.
    """
    try:
        zf = zipfile.ZipFile(io.BytesIO(dados))
    except zipfile.BadZipFile as exc:
        raise SchemaError("O arquivo .zip está corrompido ou não é um zip válido.") from exc

    # Tudo conferido pelo tamanho declarado ANTES de descompactar qualquer
    # coisa (zip bomb): por planilha, quantidade de planilhas e soma
    # (auditoria independente de 10/11/2026 — 10 x 39 MB num zip de 400 KB).
    limite_total = limite_bytes_total if limite_bytes_total is not None else 3 * limite_bytes_por_arquivo
    with zf:
        membros = []
        for info in zf.infolist():
            if info.is_dir():
                continue
            nome_base = Path(info.filename).name
            if not nome_base or nome_base.startswith((".", "_")):
                continue
            if Path(nome_base).suffix.lower() not in _EXTENSOES_TABELA:
                continue
            if info.file_size > limite_bytes_por_arquivo:
                raise SchemaError(
                    f"'{nome_base}' dentro do .zip tem {info.file_size / (1024 * 1024):.1f}MB, "
                    f"acima do limite de {limite_bytes_por_arquivo // (1024 * 1024)}MB por arquivo."
                )
            membros.append((nome_base, info))
        if len(membros) > MAX_PLANILHAS_NO_ZIP:
            raise SchemaError(
                f"O .zip tem {len(membros)} planilhas; o máximo é {MAX_PLANILHAS_NO_ZIP} "
                "(o Alfred precisa só de vendas, estoque e fornecedores)."
            )
        total = sum(info.file_size for _, info in membros)
        if total > limite_total:
            raise SchemaError(
                f"As planilhas do .zip somam {total / (1024 * 1024):.0f}MB descompactadas no total, acima do "
                f"limite de {limite_total // (1024 * 1024)}MB. Envie só os últimos meses de vendas."
            )
        extraidos: dict[str, bytes] = {}
        for nome_base, info in membros:
            extraidos[nome_base.lower()] = zf.read(info)

    return extraidos


# Colunas obrigatórias e o tipo-alvo de cada uma, por planilha (nomes canônicos,
# depois que os sinônimos abaixo já foram aplicados).
VENDAS_COLUNAS = {
    "data": "datetime64[ns]",
    "sku": "string",
    "canal": "string",
    "quantidade": "int64",
    "preco_unitario": "float64",
}

ESTOQUE_COLUNAS = {
    "sku": "string",
    "produto": "string",
    "estoque_atual": "int64",
    # "Int64" (maiúsculo — tipo nullable do pandas, não o "int64" numpy comum)
    # porque quando a coluna não vem na planilha, `ler_estoque` preenche com
    # pd.NA em vez de 0: 0 significa "usuário decidiu não ter buffer", NA
    # significa "usuário não informou nada" — e só o segundo caso faz
    # `analysis.analisar_skus` calcular um estoque de segurança estatístico
    # (ver Fase 1, item 5). Um int64 comum não consegue representar essa
    # diferença (não existe NA nele).
    "estoque_minimo": "Int64",
    "deposito": "string",
    "categoria": "string",
}

FORNECEDORES_COLUNAS = {
    "sku": "string",
    "fornecedor": "string",
    "lead_time_dias": "int64",
    # Opcional na planilha (ver SINONIMOS_FORNECEDORES/`ler_fornecedores`):
    # quando ausente, `ler_fornecedores` preenche com o próprio
    # `lead_time_dias` antes da validação de colunas, então aqui sempre
    # chega preenchida — por isso "int64" comum, sem precisar ser nullable.
    "lead_time_maximo_dias": "int64",
    "quantidade_minima_pedido": "int64",
    "custo_unitario": "float64",
    "ativo": "bool",
}

# Canais nativamente aceitos. Além destes, qualquer canal extra pode ser
# habilitado sem esperar um deploy de código via a variável de ambiente
# CANAIS_VALIDOS_EXTRA (string separada por vírgula, ex.: "Magalu,Americanas")
# — ver `_canais_validos_configurados`. Mesmo um canal fora dos dois
# conjuntos nunca derruba o arquivo inteiro: vira rejeição por linha (ver
# `ler_vendas_completa`), não `SchemaError`.
CANAIS_VALIDOS = {"Mercado Livre", "Shopee", "TikTok Shop", "Amazon", "Site próprio"}

# Jeitos comuns de escrever cada canal (comparação sem acento, maiúscula,
# espaço, "_" ou "-"). Auditoria de 10/11/2026: 'shopee', 'mercado_livre' e
# 'site' eram todos rejeitados e a análise inteira caía. A loja própria
# ("site") conta como venda: o estoque é o mesmo dos marketplaces.
APELIDOS_CANAIS = {
    "mercadolivre": "Mercado Livre",
    "mercadolibre": "Mercado Livre",
    "ml": "Mercado Livre",
    "meli": "Mercado Livre",
    "shopee": "Shopee",
    "tiktok": "TikTok Shop",
    "tiktokshop": "TikTok Shop",
    "amazon": "Amazon",
    "amazonbr": "Amazon",
    "site": "Site próprio",
    "siteproprio": "Site próprio",
    "lojapropria": "Site próprio",
    "lojavirtual": "Site próprio",
}


def _chave_canal(texto: object) -> str:
    return re.sub(r"[\s_\-.]+", "", _normalizar_nome(str(texto)))


def _padronizar_canais(serie: pd.Series, nome_planilha: str, avisos: list[str] | None) -> pd.Series:
    """Troca o jeito escrito na planilha pelo nome oficial do canal, quando
    for um apelido conhecido (ou o próprio nome com outra grafia). Avisa
    o que foi interpretado; o que não reconhece fica como está e é
    rejeitado depois, com o motivo."""
    oficiais = {_chave_canal(c): c for c in _canais_validos_configurados()}
    trocas: dict[str, str] = {}

    def _trocar(valor):
        if valor is None or (not isinstance(valor, str) and pd.isna(valor)):
            return valor
        chave = _chave_canal(valor)
        novo = oficiais.get(chave) or APELIDOS_CANAIS.get(chave)
        if novo and novo != valor:
            trocas[str(valor)] = novo
        return novo or valor

    resultado = serie.map(_trocar).astype("string")
    if trocas and avisos is not None:
        lista = ", ".join(f"'{a}' = {b}" for a, b in sorted(trocas.items()))
        avisos.append(f"{nome_planilha}: canal interpretado: {lista}")
    return resultado


def _canais_validos_configurados() -> set[str]:
    """`CANAIS_VALIDOS` mais qualquer canal extra configurado via
    `CANAIS_VALIDOS_EXTRA`. Lida a cada chamada (não só na importação do
    módulo) para que testes com `monkeypatch.setenv` funcionem sem precisar
    recarregar o módulo."""
    extra = os.environ.get("CANAIS_VALIDOS_EXTRA", "")
    canais_extra = {c.strip() for c in extra.split(",") if c.strip()}
    return CANAIS_VALIDOS | canais_extra


# ---------------------------------------------------------------------------
# Normalização de nomes de coluna: aceita variações comuns do mundo real
# (outra planilha, outro ERP, export diferente) sem exigir que o usuário
# renomeie nada. A comparação é sempre feita em minúsculo e sem acento.
# ---------------------------------------------------------------------------

SINONIMOS_VENDAS: dict[str, set[str]] = {
    "data": {"data", "data_venda", "data_pedido", "dt_venda", "data_da_venda", "order_date", "data_compra"},
    "sku": {"sku", "codigo_sku", "codigo_produto", "id_produto", "cod_sku", "cod_produto"},
    "canal": {"canal", "canal_venda", "marketplace", "plataforma", "canal_de_venda"},
    "quantidade": {"quantidade", "qtd", "qtde", "quantidade_vendida", "unidades", "quant"},
    "preco_unitario": {
        "preco_unitario",
        "valor_unitario",
        "preco_venda",
        "preco_venda_unitario",
        "unit_price",
        "valor_unitario_venda",
    },
    # Opcional: se a planilha trouxer o status do pedido, usamos para excluir
    # pedidos cancelados/devolvidos do faturamento e da velocidade de venda
    # (ver _filtrar_pedidos_validos). Não é uma coluna obrigatória — planilhas
    # sem essa informação continuam funcionando normalmente, somando tudo.
    "status_pedido": {"status_pedido", "status", "situacao_pedido", "status_da_venda", "status_venda"},
    # Opcional: identificador único do pedido, usado só pelo histórico
    # persistente (src/historico.py) para dedup entre uploads diferentes do
    # mesmo pedido. Não afeta nada em analysis.py. Sem essa coluna, o
    # histórico persistente gera um id sintético a partir do conteúdo da
    # linha (ver historico.py).
    "id_pedido": {"id_pedido", "numero_pedido", "order_id", "id_venda", "codigo_pedido", "num_pedido"},
    # Opcional: usada pelo motor de previsão (Fase 2, src/forecast.py,
    # estimar_lift_promocao) para estimar o efeito de promoção sobre a
    # demanda. Sem essa coluna, nada relacionado a promoção é calculado —
    # comportamento idêntico a antes dela existir.
    "em_promocao": {"em_promocao", "promocao", "tem_promocao", "promocional", "e_promocao"},
    # Opcionais (auditoria 05/11/2026): custos de vender, POR UNIDADE, para a
    # margem líquida. Sem nenhuma delas e sem configuração por canal
    # (ALFRED_TAXAS_CANAIS), a margem sai marcada como bruta.
    "taxa_marketplace": {
        "taxa_marketplace",
        "taxas_marketplace",
        "tarifa_venda",
        "tarifa_de_venda",
        "comissao_valor",
        "custo_marketplace",
        "taxas",
    },
    "comissao_percentual": {"comissao_percentual", "comissao_pct", "percentual_comissao", "comissao"},
    "tarifa_fixa": {"tarifa_fixa", "taxa_fixa", "custo_fixo_venda", "tarifa_fixa_unidade"},
    "frete_vendedor": {
        "frete_vendedor",
        "frete_pago_vendedor",
        "custo_frete_venda",
        "frete_venda",
        "frete_gratis_custo",
    },
}

COLUNAS_TAXAS_VENDA = ("taxa_marketplace", "comissao_percentual", "tarifa_fixa", "frete_vendedor")

# Só pedidos com um desses status contam para faturamento e velocidade de
# venda — pedido Cancelado ou Devolvido não é uma venda de verdade, mesmo que
# tenha uma linha em vendas.csv. Comparação sempre normalizada (minúsculo,
# sem acento — ver _normalizar_nome), por isso já estão escritos na forma
# normalizada aqui. Qualquer status fora desta lista (incluindo "cancelado",
# "devolvido", "pendente", "processando" etc.) é excluído, e o motivo é
# sempre reportado em `avisos` — nunca descartado silenciosamente.
STATUS_VENDA_VALIDOS_NORMALIZADOS = {"entregue", "em_transito"}

SINONIMOS_ESTOQUE: dict[str, set[str]] = {
    "sku": SINONIMOS_VENDAS["sku"],
    "produto": {"produto", "nome_produto", "descricao", "descricao_produto", "nome_do_produto"},
    "estoque_atual": {
        "estoque_atual",
        "estoque_disponivel",
        "saldo_estoque",
        "quantidade_estoque",
        "estoque",
        "qtd_estoque",
    },
    "estoque_minimo": {
        "estoque_minimo",
        "estoque_seguranca",
        "estoque_de_seguranca",
        "minimo",
        "estoque_min",
    },
    "deposito": {"deposito", "armazem", "local_estoque", "warehouse", "centro_distribuicao", "galpao"},
    # Opcionais (auditoria 05/11/2026): unidades já vendidas e ainda não
    # despachadas (saem do disponível) e unidades de compras anteriores a
    # caminho (entram na posição de estoque), com a data prevista de chegada.
    "reservado": {"reservado", "estoque_reservado", "qtd_reservada", "quantidade_reservada", "reserva"},
    "em_transito": {
        "em_transito",
        "estoque_em_transito",
        "transito",
        "qtd_em_transito",
        "a_caminho",
        "pedido_em_aberto",
        "compra_em_transito",
        "unidades_em_transito",
        "quantidade_em_transito",
        "qtd_transito",
        "transito_unidades",
        "em_transito_unidades",
        "estoque_transito",
    },
    "data_chegada_transito": {
        "data_chegada_transito",
        "data_chegada",
        "data_prevista_chegada",
        "previsao_chegada",
        "eta",
    },
    # Opcional: "full" marca o depósito como estoque de fulfillment do
    # marketplace (Full do Mercado Livre, Full da Shopee, FBA). Sem a coluna,
    # o nome do depósito com "full"/"fba"/"fulfillment" também marca.
    "tipo_deposito": {"tipo_deposito", "tipo_estoque", "fulfillment", "tipo_armazem"},
    # Opcional (auditoria 10/11/2026): custo pago pelo que está em estoque.
    # Usado só para o dinheiro parado em estoque; a compra usa o fornecedor.
    "custo_medio_estoque": {
        "custo_medio_estoque",
        "custo_unitario",
        "custo_medio",
        "custo_unitario_estoque",
        "custo_estoque",
        "valor_unitario_estoque",
    },
    # Opcional (ver DEFAULTS_ESTOQUE): usada pelo motor de previsão (Fase 2,
    # src/forecast.py) como fallback de sazonalidade/evento de calendário
    # para um SKU com pouco histórico próprio — herda o fator da categoria
    # em vez do agregado da loja inteira.
    "categoria": {"categoria", "categoria_produto", "linha_de_produto", "departamento", "familia", "família"},
}

SINONIMOS_FORNECEDORES: dict[str, set[str]] = {
    "sku": SINONIMOS_VENDAS["sku"],
    "fornecedor": {"fornecedor", "nome_fornecedor", "supplier", "razao_social_fornecedor"},
    "lead_time_dias": {
        "lead_time_dias",
        "prazo_entrega_dias",
        "lead_time",
        "tempo_entrega_dias",
        "prazo_entrega",
        "prazo_de_entrega_dias",
    },
    # Opcional (ver DEFAULTS_FORNECEDORES/`ler_fornecedores`): pior caso de
    # lead time já visto desse fornecedor, usado pelo método de fallback
    # (pico de demanda) do estoque de segurança calculado (Fase 1, item 5)
    # quando o SKU tem pouco histórico de venda para o método estatístico.
    "lead_time_maximo_dias": {
        "lead_time_maximo_dias",
        "lead_time_maximo",
        "prazo_entrega_maximo_dias",
        "prazo_maximo_entrega",
        "lead_time_pior_caso",
    },
    "quantidade_minima_pedido": {
        "quantidade_minima_pedido",
        "pedido_minimo_unidades",
        "moq",
        "quantidade_minima",
        "pedido_minimo",
        "qtd_minima_pedido",
    },
    "custo_unitario": {
        "custo_unitario",
        "preco_custo_unitario",
        "custo",
        "valor_custo",
        "preco_custo",
        "preco_de_custo",
    },
    "ativo": {"ativo", "status_ativo", "fornecedor_ativo", "situacao"},
    # Opcionais (auditoria 05/11/2026): custo total de compra = custo ×
    # (1 + impostos%) + frete por unidade; e múltiplo de caixa (a compra
    # sobe para o próximo múltiplo — o fornecedor só vende caixas fechadas).
    "frete_unitario": {"frete_unitario", "frete_por_unidade", "frete", "custo_frete_unitario", "frete_compra"},
    "impostos_percentual": {
        "impostos_percentual",
        "impostos",
        "imposto_percentual",
        "aliquota_impostos",
        "impostos_compra_percentual",
    },
    # Opcional (auditoria 10/11/2026): dias para pagar o fornecedor (0 = à vista).
    "prazo_pagamento_dias": {
        "prazo_pagamento_dias",
        "prazo_pagamento",
        "prazo_de_pagamento",
        "prazo_de_pagamento_dias",
        "condicao_pagamento_dias",
        "dias_para_pagamento",
    },
    "multiplo_caixa": {
        "multiplo_caixa",
        "unidades_por_caixa",
        "qtd_por_caixa",
        "caixa_com",
        "embalagem_master",
        "multiplo_compra",
        "multiplo",
    },
}

# Colunas opcionais: se realmente não existirem (nem por sinônimo), assume-se
# este valor-padrão em vez de falhar — sempre reportado em `avisos`. Nenhuma
# delas é um dado de negócio sensível (preço, custo, quantidade); são todas
# metadados ou convenções seguras (ex.: fornecedor listado é considerado ativo
# até dizerem o contrário).
# `estoque_minimo` (estoque.csv) e `lead_time_maximo_dias` (fornecedores.csv)
# NÃO entram aqui porque o valor-padrão de cada um não é uma constante fixa
# (ver o tratamento específico em `ler_estoque`/`ler_fornecedores`): o
# primeiro precisa ficar indistinguível de "ausente" (pd.NA) para
# `analysis.analisar_skus` saber quando calcular um estoque de segurança; o
# segundo copia o valor de `lead_time_dias` da própria linha.
DEFAULTS_ESTOQUE = {"deposito": "Não informado", "categoria": "Sem categoria"}
DEFAULTS_FORNECEDORES = {"ativo": True}


def _normalizar_nome(nome: str) -> str:
    """minúsculo, sem acento, sem espaços/símbolos — para comparar nomes de coluna."""
    texto = str(nome).strip().lower()
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    texto = re.sub(r"[^a-z0-9]+", "_", texto).strip("_")
    return texto


# ---------------------------------------------------------------------------
# Identificação de qual planilha é qual SEM depender do nome do arquivo —
# usada quando o nome não traz nenhuma das palavras "venda"/"estoque"/
# "fornecedor" (arquivo baixado com outro nome, renomeado pelo usuário etc.).
# Em vez de recusar o upload, olha as colunas de dentro e compara contra os
# mesmos dicionários de sinônimo já usados para validar cada planilha.
# ---------------------------------------------------------------------------

_COLUNAS_OBRIGATORIAS = {
    "vendas": VENDAS_COLUNAS,
    "estoque": ESTOQUE_COLUNAS,
    "fornecedores": FORNECEDORES_COLUNAS,
}

_ESQUEMAS_CONHECIDOS = {
    "vendas": SINONIMOS_VENDAS,
    "estoque": SINONIMOS_ESTOQUE,
    "fornecedores": SINONIMOS_FORNECEDORES,
}


def _pontuar_schema(colunas_normalizadas: set[str], sinonimos: dict[str, set[str]]) -> int:
    """Conta quantas colunas canônicas desse schema têm alguma variante
    presente no arquivo (cada dicionário de sinônimos já inclui o próprio
    nome canônico como uma das variantes)."""
    return sum(1 for variantes in sinonimos.values() if variantes & colunas_normalizadas)


def identificar_planilha_por_conteudo(nome_arquivo: str, dados: bytes) -> str | None:
    """Tenta descobrir se um arquivo é vendas/estoque/fornecedores só pelas
    colunas de dentro, para quando o nome do arquivo não dá nenhuma pista.

    Só devolve uma resposta quando ela é claramente a melhor: o schema
    vencedor precisa cobrir pelo menos metade das suas colunas esperadas E
    ter mais acertos que qualquer um dos outros dois. Em caso de empate,
    poucos acertos, ou o arquivo nem conseguir ser lido como planilha,
    devolve None — não adivinha às cegas; nesse caso o upload continua
    pedindo para o usuário confirmar/renomear, em vez de arriscar classificar
    a planilha errada como a planilha certa.
    """
    buffer = io.BytesIO(dados)
    buffer.name = nome_arquivo
    try:
        df = _ler_planilha(buffer, nome_arquivo)
    except Exception:  # noqa: BLE001 — falha aqui é registrada e nunca derruba o fluxo principal
        return None

    colunas = {_normalizar_nome(c) for c in df.columns}
    pontuacoes = {rotulo: _pontuar_schema(colunas, s) for rotulo, s in _ESQUEMAS_CONHECIDOS.items()}

    melhor_rotulo = max(pontuacoes, key=pontuacoes.get)
    melhor_pontos = pontuacoes[melhor_rotulo]
    # Metade das colunas OBRIGATÓRIAS (não de todas as conhecidas): cada coluna
    # opcional nova não pode tornar uma planilha antes reconhecida irreconhecível.
    minimo_necessario = len(_COLUNAS_OBRIGATORIAS[melhor_rotulo]) / 2
    if melhor_pontos < minimo_necessario:
        return None

    segundo_lugar = max((p for r, p in pontuacoes.items() if r != melhor_rotulo), default=0)
    if segundo_lugar >= melhor_pontos:
        return None  # empate ou ambíguo demais: não arrisca

    return melhor_rotulo


def _mapear_colunas(
    df: pd.DataFrame,
    sinonimos: dict[str, set[str]],
    defaults: dict | None,
    nome_planilha: str,
) -> tuple[pd.DataFrame, list[str]]:
    """Renomeia colunas para os nomes canônicos usando o dicionário de sinônimos
    (comparação normalizada) e preenche defaults para colunas opcionais ausentes.
    Retorna o DataFrame ajustado e a lista de avisos (o que foi mapeado/assumido).
    """
    avisos: list[str] = []
    normalizados = {_normalizar_nome(c): c for c in df.columns}
    renomear: dict[str, str] = {}

    for canonico, variantes in sinonimos.items():
        if canonico in df.columns:
            continue
        for variante in variantes:
            if variante in normalizados:
                original = normalizados[variante]
                renomear[original] = canonico
                avisos.append(f"{nome_planilha}: coluna '{original}' interpretada como '{canonico}'")
                break

    df = df.rename(columns=renomear)

    for coluna, valor_padrao in (defaults or {}).items():
        if coluna not in df.columns:
            df[coluna] = valor_padrao
            avisos.append(f"{nome_planilha}: coluna '{coluna}' ausente, assumida como {valor_padrao!r}")

    return df, avisos


# ---------------------------------------------------------------------------
# Parsing tolerante de números, datas e booleanos em formatos comuns no Brasil.
# ---------------------------------------------------------------------------


def _parse_numero_br(serie: pd.Series) -> pd.Series:
    """Converte uma coluna que pode estar em formato brasileiro (ex.: "R$ 1.234,56",
    "1234,56") ou já numérico. Só mexe em valores que não são numéricos de cara."""
    if pd.api.types.is_numeric_dtype(serie):
        return serie

    def _limpar(valor: object) -> object:
        # `pd.isna` (em vez de só checar `isinstance(valor, float)`) também
        # reconhece `pd.NA` (coluna nullable "Int64", ver `estoque_minimo`
        # ausente em `ler_estoque`) e `pd.NaT`, não só `float('nan')` —
        # sem isso, um valor ausente virava o texto literal "<NA>" aqui.
        if valor is None or pd.isna(valor):
            return valor
        texto = str(valor).strip()
        texto = re.sub(r"[^\d,.\-]", "", texto)  # remove "R$", espaços, etc.
        if "," in texto and "." in texto:
            texto = texto.replace(".", "").replace(",", ".")  # 1.234,56 -> 1234.56
        elif "," in texto:
            texto = texto.replace(",", ".")  # 1234,56 -> 1234.56
        return texto

    return serie.map(_limpar)


VALORES_VERDADEIROS_PT = {"true", "1", "sim", "s", "ativo", "yes", "y"}
VALORES_FALSOS_PT = {"false", "0", "nao", "não", "n", "inativo", "no"}


def _parse_booleano_pt(serie: pd.Series) -> pd.Series:
    if serie.dtype == bool:
        return serie

    def _converter(valor: object) -> bool:
        if isinstance(valor, bool):
            return valor
        texto = _normalizar_nome(str(valor))
        if texto in VALORES_VERDADEIROS_PT:
            return True
        if texto in VALORES_FALSOS_PT:
            return False
        raise ValueError(f"valor booleano não reconhecido: {valor!r}")

    return serie.map(_converter)


# Ano primeiro (AAAA-MM-DD ou AAAA/MM/DD, com ou sem hora) é uma data sem
# ambiguidade — nunca deve ser tratada como "dia primeiro". Só o restante
# (ex.: DD/MM/AAAA) é ambíguo o suficiente para precisar de dayfirst.
_PADRAO_DATA_ANO_PRIMEIRO = re.compile(r"^\d{4}[-/]\d{1,2}[-/]\d{1,2}([ T].*)?$")


def _parse_data_tolerante(serie: pd.Series) -> pd.Series:
    """Converte uma coluna de datas tolerando tanto formato ano-primeiro
    (AAAA-MM-DD, sempre ano-mês-dia — nunca ambíguo) quanto formatos
    ambíguos como DD/MM/AAAA (assume dia primeiro, padrão brasileiro).

    Fazer isso por linha evita dois problemas do pd.to_datetime(dayfirst=True)
    puro: (1) ele tenta inferir um único formato para a coluna inteira e
    quebra quando datas ISO "ambíguas" (ex.: 2026-05-03) aparecem junto com
    outras que não cabem nesse formato; (2) mesmo quando não quebra, aplicar
    dayfirst a uma data ano-primeiro pode trocar dia e mês silenciosamente.
    """
    textos = serie.astype("string")
    ano_primeiro = textos.str.match(_PADRAO_DATA_ANO_PRIMEIRO, na=False)

    resultado = pd.Series(pd.NaT, index=serie.index, dtype="datetime64[ns]")
    if ano_primeiro.any():
        resultado.loc[ano_primeiro] = pd.to_datetime(textos[ano_primeiro], format="ISO8601", errors="raise")
    if (~ano_primeiro).any():
        resultado.loc[~ano_primeiro] = pd.to_datetime(
            textos[~ano_primeiro], dayfirst=True, errors="raise", format="mixed"
        )
    return resultado


def _validar_colunas(df: pd.DataFrame, esperado: dict[str, str], nome_planilha: str) -> None:
    faltando = [c for c in esperado if c not in df.columns]
    if faltando:
        raise SchemaError(
            f"{nome_planilha}: colunas obrigatórias ausentes: {faltando}. Colunas encontradas: {list(df.columns)}"
        )


COLUNA_LINHA = "_linha"  # nº da linha no arquivo original (cabeçalho do arquivo = linha do cabeçalho)


def _converter_coluna_tolerante(serie: pd.Series, tipo: str) -> tuple[pd.Series, pd.Series]:
    """Converte uma coluna valor a valor, sem nunca levantar exceção: devolve
    (coluna convertida, máscara das linhas cujo valor não pôde ser convertido).
    Vazio em coluna obrigatória também é inválido, exceto no tipo nullable
    "Int64" (ex.: estoque_minimo), em que vazio significa "não informado"."""
    vazio = serie.isna() | (serie.astype("string").str.strip() == "")
    if tipo == "datetime64[ns]":
        textos = serie.astype("string").str.strip()
        ano_primeiro = textos.str.match(_PADRAO_DATA_ANO_PRIMEIRO, na=False)
        convertido = pd.Series(pd.NaT, index=serie.index, dtype="datetime64[ns]")
        if ano_primeiro.any():
            convertido.loc[ano_primeiro] = pd.to_datetime(textos[ano_primeiro], format="ISO8601", errors="coerce")
        resto = ~ano_primeiro & ~vazio
        if resto.any():
            convertido.loc[resto] = pd.to_datetime(textos[resto], dayfirst=True, errors="coerce", format="mixed")
        return convertido, convertido.isna()
    if tipo == "string":
        convertido = serie.astype("string").str.strip()
        return convertido, vazio
    if tipo == "bool":

        def _bool(valor):
            if isinstance(valor, bool):
                return valor
            texto = _normalizar_nome(str(valor))
            if texto in VALORES_VERDADEIROS_PT:
                return True
            if texto in VALORES_FALSOS_PT:
                return False
            return None

        mapeado = serie.map(_bool)
        invalido = mapeado.isna()
        return mapeado.where(~invalido, False).astype("bool"), invalido
    # numéricos
    numeros = pd.to_numeric(_parse_numero_br(serie), errors="coerce")
    invalido = numeros.isna() & ~vazio
    if tipo in ("int64", "Int64"):
        invalido |= numeros.notna() & (numeros % 1 != 0)
    if tipo != "Int64":
        invalido |= vazio
    if tipo == "Int64":
        convertido = numeros.where(~invalido).round().astype("Int64")
    elif tipo == "int64":
        convertido = numeros.where(~invalido, 0).round().astype("int64")
    else:
        convertido = numeros.where(~invalido, 0.0).astype("float64")
    return convertido, invalido


def _converter_tipos(
    df: pd.DataFrame,
    esperado: dict[str, str],
    nome_planilha: str,
    rejeicoes: list[dict] | None = None,
) -> pd.DataFrame:
    """Converte as colunas obrigatórias para o tipo certo. Uma linha com valor
    que não dá para converter (texto onde devia haver número, data
    impossível, SKU vazio) é REJEITADA — sai da análise e vai para
    `rejeicoes` com a linha do arquivo e o motivo; as demais linhas seguem."""
    df = df.copy()
    invalidas = pd.Series(False, index=df.index)
    motivos: dict[object, list[str]] = {}
    originais = df[list(esperado)].copy()
    for coluna, tipo in esperado.items():
        convertido, invalido = _converter_coluna_tolerante(df[coluna], tipo)
        df[coluna] = convertido
        for idx in df.index[invalido]:
            bruto = originais.at[idx, coluna]
            texto = "" if bruto is None or (not isinstance(bruto, str) and pd.isna(bruto)) else str(bruto).strip()
            motivos.setdefault(idx, []).append(
                f"{coluna} vazio"
                if texto == ""
                else f"valor inválido em {coluna} ({texto!r} não é {_DESCRICAO_TIPO[tipo]})"
            )
        invalidas |= invalido
    if invalidas.any():
        _registrar_rejeicoes(
            df.assign(**{c: originais[c] for c in esperado}),
            invalidas,
            nome_planilha,
            lambda linha: "; ".join(motivos[linha.name]),
            rejeicoes,
        )
    return df.loc[~invalidas]


_DESCRICAO_TIPO = {
    "datetime64[ns]": "uma data válida",
    "string": "um texto",
    "bool": "sim/não",
    "int64": "um número inteiro",
    "Int64": "um número inteiro",
    "float64": "um número",
}


def _status_normalizado(df: pd.DataFrame) -> pd.Series:
    """Status do pedido normalizado (minúsculo, sem acento). Planilhas sem a
    coluna de status recebem "sem_status" em toda linha — usado pelo histórico
    persistente (src/historico.py) para tratar "sem informação de status"
    como venda válida, igual ao comportamento retrocompatível desta função."""
    if "status_pedido" not in df.columns:
        return pd.Series("sem_status", index=df.index, dtype="string")
    normalizado = df["status_pedido"].astype("string").fillna("").map(_normalizar_nome)
    return normalizado.mask(normalizado == "", "sem_status")


def _filtrar_pedidos_validos(df: pd.DataFrame, avisos: list[str] | None) -> pd.DataFrame:
    """Se a planilha trouxer uma coluna de status do pedido, remove pedidos
    Cancelado/Devolvido/pendentes etc. antes de qualquer cálculo de
    faturamento ou velocidade de venda — um pedido cancelado não é uma venda
    real, mesmo tendo uma linha em vendas.csv. Sem essa coluna, não filtra
    nada (comportamento anterior, preservado)."""
    if "status_pedido" not in df.columns:
        return df

    status_normalizado = df["status_normalizado"] if "status_normalizado" in df.columns else _status_normalizado(df)
    mascara_valida = status_normalizado.isin(STATUS_VENDA_VALIDOS_NORMALIZADOS)

    n_excluidos = int((~mascara_valida).sum())
    if n_excluidos > 0 and avisos is not None:
        status_excluidos = sorted(df.loc[~mascara_valida, "status_pedido"].astype(str).unique())
        avisos.append(
            f"{df.attrs.get('nome_planilha', 'vendas.csv')}: {n_excluidos} pedido(s) excluído(s) "
            "do faturamento e da velocidade de "
            "venda por status não confirmado (mantidos apenas Entregue/Em Trânsito) — status "
            f"encontrados e excluídos: {', '.join(status_excluidos)}"
        )

    return df.loc[mascara_valida].reset_index(drop=True)


# ---------------------------------------------------------------------------
# Validação linha a linha: um valor inválido numa linha (canal desconhecido,
# SKU duplicado, quantidade/preço negativo) nunca mais derruba o arquivo
# inteiro com SchemaError — a linha é removida e descrita em `rejeicoes`
# (planilha, linha, motivo, dados), e as demais linhas seguem processadas
# normalmente. Isso é diferente de um problema ESTRUTURAL (coluna obrigatória
# ausente, arquivo ilegível), que continua sendo SchemaError — não há uma
# "linha" sensata para apontar quando o problema é do arquivo como um todo.
# ---------------------------------------------------------------------------


def _coletar_rejeicoes(
    df: pd.DataFrame, mascara_invalida: pd.Series, nome_planilha: str, motivo_por_linha
) -> list[dict]:
    """`motivo_por_linha` recebe a Series de uma linha reprovada e devolve o
    texto do motivo (pode variar por linha, ex.: incluir o valor inválido).
    O número da linha é o do ARQUIVO original, como aparece no Excel
    (coluna `_linha`, gravada na leitura — conta título, linhas em branco e
    o cabeçalho); sem ela, assume cabeçalho na linha 1."""
    rejeicoes = []
    for idx in df.index[mascara_invalida]:
        linha = df.loc[idx]
        numero = int(linha[COLUNA_LINHA]) if COLUNA_LINHA in df.columns else int(idx) + 2
        rejeicoes.append(
            {
                "planilha": nome_planilha,
                "linha": numero,
                "motivo": motivo_por_linha(linha),
                "dados": {str(chave): str(valor) for chave, valor in linha.items() if chave != COLUNA_LINHA},
            }
        )
    return rejeicoes


def _registrar_rejeicoes(df, mascara, nome_planilha, motivo_por_linha, rejeicoes: list[dict] | None) -> None:
    if rejeicoes is not None and mascara.any():
        rejeicoes.extend(_coletar_rejeicoes(df, mascara, nome_planilha, motivo_por_linha))


def ler_vendas_completa(
    caminho: str | Path,
    avisos: list[str] | None = None,
    rejeicoes: list[dict] | None = None,
) -> pd.DataFrame:
    """Como `ler_vendas`, mas SEM aplicar o filtro de status: inclui também
    pedidos Cancelado/Devolvido/pendentes etc., com uma coluna extra
    `status_normalizado`. Usado só pelo histórico persistente
    (src/historico.py), que precisa da taxa de cancelamento por período e
    quer guardar todo pedido já visto, não somente os válidos para
    faturamento. `analisar_skus` e o restante do pipeline continuam usando
    exclusivamente `ler_vendas` (só pedidos válidos)."""
    nome_planilha = _nome_para_mensagem(caminho, "vendas")
    df = _ler_planilha(caminho, nome_planilha)
    if avisos is not None:
        avisos.extend(df.attrs.get("avisos_leitura", []))
    df.attrs.pop("avisos_leitura", None)
    df, novos_avisos = _mapear_colunas(df, SINONIMOS_VENDAS, None, nome_planilha)
    if avisos is not None:
        avisos.extend(novos_avisos)

    _validar_colunas(df, VENDAS_COLUNAS, nome_planilha)
    df = _converter_tipos(df, VENDAS_COLUNAS, nome_planilha, rejeicoes)

    if "em_promocao" in df.columns:
        try:
            df["em_promocao"] = _parse_booleano_pt(df["em_promocao"]).astype("bool")
        except ValueError:
            # Coluna opcional com valor que não dá para interpretar como
            # booleano — descarta só ela (nunca o upload inteiro) e avisa;
            # o motor de previsão simplesmente não estima efeito de
            # promoção sem essa coluna, igual a se ela nunca existisse.
            df = df.drop(columns=["em_promocao"])
            if avisos is not None:
                avisos.append(
                    f"{nome_planilha}: coluna 'em_promocao' tinha um valor não reconhecido como "
                    "booleano — ignorada (nenhum efeito de promoção será estimado)"
                )

    for coluna in COLUNAS_TAXAS_VENDA:
        if coluna in df.columns:
            df[coluna] = pd.to_numeric(_parse_numero_br(df[coluna]), errors="coerce").astype("float64")

    df["canal"] = _padronizar_canais(df["canal"], nome_planilha, avisos)
    canais_validos = _canais_validos_configurados()
    mascara_canal_invalido = ~df["canal"].isin(canais_validos)
    mascara_qtd_negativa = df["quantidade"] < 0
    mascara_preco_negativo = df["preco_unitario"] < 0

    rejeicoes_locais = (
        _coletar_rejeicoes(
            df, mascara_canal_invalido, nome_planilha, lambda linha: f"canal desconhecido: {linha['canal']!r}"
        )
        + _coletar_rejeicoes(
            df, mascara_qtd_negativa, nome_planilha, lambda linha: f"quantidade negativa: {linha['quantidade']}"
        )
        + _coletar_rejeicoes(
            df,
            mascara_preco_negativo,
            nome_planilha,
            lambda linha: f"preco_unitario negativo: {linha['preco_unitario']}",
        )
    )
    if rejeicoes is not None:
        rejeicoes.extend(rejeicoes_locais)

    mascara_invalida = mascara_canal_invalido | mascara_qtd_negativa | mascara_preco_negativo
    df = df.loc[~mascara_invalida].reset_index(drop=True)

    # Sem número do pedido não dá para separar repetição de duas vendas
    # iguais no mesmo dia: conta as duas, mas avisa (auditoria 10/11/2026).
    if "id_pedido" not in df.columns and avisos is not None:
        colunas_dado = [c for c in df.columns if c != COLUNA_LINHA]
        repetidas = int(df.duplicated(subset=colunas_dado, keep="first").sum())
        if repetidas:
            avisos.append(
                f"{nome_planilha}: {repetidas} linha(s) idêntica(s) a outra (mesma data, SKU, canal, quantidade e "
                "preço). Sem a coluna id_pedido o Alfred não sabe se é exportação repetida ou duas vendas iguais, "
                "e contou todas — se for repetição, a venda média está inflada; inclua id_pedido na planilha."
            )

    # Pedido repetido (mesmo id_pedido + SKU — típico de juntar dois exports
    # que se sobrepõem) conta UMA vez: fica a última ocorrência (o status mais
    # recente do pedido) e as outras viram rejeição com aviso. O mesmo
    # id_pedido com SKUs diferentes é um pedido com vários itens — normal.
    if "id_pedido" in df.columns:
        ids = df["id_pedido"].astype("string").str.strip()
        com_id = ids.notna() & (ids != "")
        chave = pd.DataFrame({"id": ids, "sku": df["sku"]})
        duplicada = com_id & chave.duplicated(keep="last")
        if duplicada.any():
            ultima_linha = {
                (i, k): n
                for i, k, n in zip(ids[com_id], df.loc[com_id, "sku"], df.loc[com_id, COLUNA_LINHA], strict=False)
            }
            _registrar_rejeicoes(
                df,
                duplicada,
                nome_planilha,
                lambda linha: (
                    f"pedido duplicado: id_pedido {str(linha['id_pedido']).strip()!r} com SKU {linha['sku']!r} "
                    f"também está na linha {ultima_linha[(str(linha['id_pedido']).strip(), linha['sku'])]} "
                    "(contado uma vez só)"
                ),
                rejeicoes,
            )
            if avisos is not None:
                avisos.append(
                    f"{nome_planilha}: {int(duplicada.sum())} linha(s) de pedido duplicado (mesmo id_pedido e SKU) "
                    "contada(s) uma vez só — ficou a última ocorrência de cada pedido."
                )
            df = df.loc[~duplicada].reset_index(drop=True)

    df["status_normalizado"] = _status_normalizado(df)
    df.attrs["nome_planilha"] = nome_planilha
    return df.drop(columns=[COLUNA_LINHA], errors="ignore")


def ler_vendas(
    caminho: str | Path,
    avisos: list[str] | None = None,
    rejeicoes: list[dict] | None = None,
) -> pd.DataFrame:
    df = ler_vendas_completa(caminho, avisos, rejeicoes)
    nome_planilha = df.attrs.get("nome_planilha", "vendas.csv")
    df = _filtrar_pedidos_validos(df, avisos)
    df = df.drop(columns=["status_normalizado"])
    df.attrs["nome_planilha"] = nome_planilha
    return df


_PALAVRAS_FULL = ("full", "fba", "fulfillment", "fulfilment")


def _e_deposito_full(deposito: object, tipo: object) -> bool:
    texto = f"{deposito or ''} {tipo or ''}".lower()
    return any(re.search(rf"\b{p}\b", texto) for p in _PALAVRAS_FULL)


def _full_por_canal(grupo: pd.DataFrame) -> dict[str, int]:
    resultado: dict[str, int] = {}
    tipos = grupo["tipo_deposito"] if "tipo_deposito" in grupo.columns else [None] * len(grupo)
    for e_full, deposito, tipo, qtd in zip(
        grupo["_full"], grupo["deposito"], tipos, grupo["estoque_atual"], strict=True
    ):
        if e_full:
            canal = _canal_do_full(deposito, tipo)
            resultado[canal] = resultado.get(canal, 0) + int(qtd)
    return resultado


def _canal_do_full(deposito: object, tipo: object) -> str:
    """Canal que um depósito de fulfillment atende, pelo nome. "Full" sozinho
    é o nome do serviço do Mercado Livre, por isso é o padrão."""
    texto = _normalizar_nome(f"{deposito or ''} {tipo or ''}")
    if "shopee" in texto:
        return "Shopee"
    if "amazon" in texto or re.search(r"(^|[^a-z])fba([^a-z]|$)", texto):
        return "Amazon"
    if "magalu" in texto or "magazine" in texto:
        return "Magalu"
    if "tiktok" in texto:
        return "TikTok Shop"
    return "Mercado Livre"


def _custo_medio_ponderado(grupo: pd.DataFrame) -> float | None:
    """Custo médio do SKU entre os depósitos, ponderado pela quantidade de
    cada um (sem quantidade, média simples). None se não houver custo."""
    if "custo_medio_estoque" not in grupo.columns:
        return None
    custos = pd.to_numeric(_parse_numero_br(grupo["custo_medio_estoque"]), errors="coerce")
    validos = custos.notna() & (custos > 0)
    if not validos.any():
        return None
    pesos = grupo.loc[validos, "estoque_atual"].clip(lower=0)
    if pesos.sum() > 0:
        return float((custos[validos] * pesos).sum() / pesos.sum())
    return float(custos[validos].mean())


def _agregar_estoque_por_sku(df: pd.DataFrame, nome_planilha: str, avisos: list[str] | None) -> pd.DataFrame:
    """Uma linha por SKU, SOMANDO os depósitos (galpões, CNPJs, Full) em vez
    de descartar as linhas repetidas — a regra antiga (ficar só com a 1ª
    linha do SKU) jogava fora o estoque dos outros depósitos e fazia o
    Alfred sugerir compra de produto que já existia no Full.

    - `estoque_fisico`: soma do que está em todos os depósitos;
    - `estoque_reservado`: vendido e ainda não despachado (sai do disponível);
    - `estoque_atual`: DISPONÍVEL = físico − reservado (nunca abaixo de 0);
    - `estoque_em_transito` e `data_chegada_transito` (a mais próxima);
    - `estoque_full` e `estoque_por_deposito` (quebra para o relatório).
    """
    df = df.copy()
    tipos = df["tipo_deposito"] if "tipo_deposito" in df.columns else [None] * len(df)
    df["_full"] = [_e_deposito_full(d, t) for d, t in zip(df["deposito"], tipos, strict=True)]

    linhas = []
    for sku, grupo in df.groupby("sku", sort=False):
        por_deposito: dict[str, int] = {}
        for deposito, qtd in zip(grupo["deposito"], grupo["estoque_atual"], strict=False):
            chave = str(deposito)
            por_deposito[chave] = por_deposito.get(chave, 0) + int(qtd)
        fisico = int(grupo["estoque_atual"].sum())
        reservado = int(grupo["reservado"].sum())
        disponivel = fisico - reservado
        if disponivel < 0 and avisos is not None:
            avisos.append(
                f"{nome_planilha}: SKU {sku!r} tem mais unidades reservadas ({reservado}) do que em estoque "
                f"({fisico}) — disponível considerado 0."
            )
        minimos = grupo["estoque_minimo"].dropna()
        chegadas = grupo["data_chegada_transito"].dropna()
        primeira = grupo.iloc[0]
        linhas.append(
            {
                "sku": sku,
                "produto": primeira["produto"],
                "categoria": primeira["categoria"],
                "deposito": ", ".join(por_deposito),
                "estoque_fisico": fisico,
                "estoque_reservado": reservado,
                "estoque_atual": max(disponivel, 0),
                "estoque_em_transito": int(grupo["em_transito"].sum()),
                "data_chegada_transito": chegadas.min() if not chegadas.empty else pd.NaT,
                "estoque_full": int(grupo.loc[grupo["_full"], "estoque_atual"].sum()),
                "estoque_full_por_canal": _full_por_canal(grupo),
                "estoque_por_deposito": por_deposito,
                "estoque_minimo": int(minimos.sum()) if not minimos.empty else pd.NA,
                "custo_medio_estoque": _custo_medio_ponderado(grupo),
                "estoque_negativo_informado": int(grupo["_negativo"].sum()) if "_negativo" in grupo.columns else 0,
            }
        )
    colunas = [
        "sku",
        "produto",
        "categoria",
        "deposito",
        "estoque_fisico",
        "estoque_reservado",
        "estoque_atual",
        "estoque_em_transito",
        "data_chegada_transito",
        "estoque_full",
        "estoque_full_por_canal",
        "estoque_por_deposito",
        "estoque_minimo",
        "custo_medio_estoque",
        "estoque_negativo_informado",
    ]
    resultado = pd.DataFrame(linhas, columns=colunas)
    resultado["custo_medio_estoque"] = pd.to_numeric(resultado["custo_medio_estoque"], errors="coerce")
    resultado["sku"] = resultado["sku"].astype("string")
    resultado["estoque_minimo"] = resultado["estoque_minimo"].astype("Int64")
    for coluna in ("estoque_fisico", "estoque_reservado", "estoque_atual", "estoque_em_transito", "estoque_full"):
        resultado[coluna] = resultado[coluna].astype("int64")
    resultado["data_chegada_transito"] = pd.to_datetime(resultado["data_chegada_transito"])
    return resultado


def ler_estoque(
    caminho: str | Path,
    avisos: list[str] | None = None,
    rejeicoes: list[dict] | None = None,
) -> pd.DataFrame:
    nome_planilha = _nome_para_mensagem(caminho, "estoque")
    df = _ler_planilha(caminho, nome_planilha)
    if avisos is not None:
        avisos.extend(df.attrs.get("avisos_leitura", []))
    df.attrs.pop("avisos_leitura", None)
    df, novos_avisos = _mapear_colunas(df, SINONIMOS_ESTOQUE, DEFAULTS_ESTOQUE, nome_planilha)
    if avisos is not None:
        avisos.extend(novos_avisos)

    # `estoque_minimo` ausente vira pd.NA (nunca 0): 0 é uma decisão do
    # usuário ("não quero buffer neste SKU"), NA é "o usuário não informou
    # nada" — só o segundo caso faz `analysis.analisar_skus` calcular um
    # estoque de segurança estatístico/fallback em vez de usar um override
    # manual (Fase 1, item 5).
    if "estoque_minimo" not in df.columns:
        df["estoque_minimo"] = pd.NA
        if avisos is not None:
            avisos.append(
                f"{nome_planilha}: coluna 'estoque_minimo' ausente — o Alfred vai calcular um valor "
                "estatisticamente para cada SKU em vez de assumir 0 (ver 'estoque_minimo_origem' "
                "no resultado da análise)"
            )

    _validar_colunas(df, ESTOQUE_COLUNAS, nome_planilha)
    df = _converter_tipos(df, ESTOQUE_COLUNAS, nome_planilha, rejeicoes)

    # Coluna que parece ser de estoque em trânsito, mas com nome que o Alfred
    # não reconhece: avisa em vez de ignorar em silêncio (a compra sairia em
    # dobro — auditoria de 10/11/2026).
    if "em_transito" not in df.columns and avisos is not None:
        parecidas = [c for c in df.columns if "transit" in _normalizar_nome(str(c))]
        if parecidas:
            avisos.append(
                f"{nome_planilha}: coluna(s) {parecidas} parece(m) ser estoque em trânsito, mas o nome não foi "
                "reconhecido e foi ignorado — renomeie para 'em_transito' para o Alfred descontar da compra."
            )

    for coluna in ("reservado", "em_transito"):
        if coluna in df.columns:
            convertido = pd.to_numeric(_parse_numero_br(df[coluna]), errors="coerce")
            df[coluna] = convertido.fillna(0).astype("int64")
        else:
            df[coluna] = 0
    if "data_chegada_transito" in df.columns:
        df["data_chegada_transito"] = pd.to_datetime(
            df["data_chegada_transito"].astype("string"), dayfirst=True, errors="coerce", format="mixed"
        )
    else:
        df["data_chegada_transito"] = pd.NaT
    if df["em_transito"].sum() > 0 and df.loc[df["em_transito"] > 0, "data_chegada_transito"].isna().any():
        if avisos is not None:
            avisos.append(
                f"{nome_planilha}: há estoque em trânsito sem data prevista de chegada — ele conta para a "
                "quantidade a comprar, mas não para afastar o risco de ruptura (informe a data para isso)."
            )

    # A mesma combinação SKU + depósito repetida é erro de digitação/export
    # (conta uma vez, com aviso). O mesmo SKU em depósitos DIFERENTES é o
    # caso normal de quem tem vários galpões/CNPJs/Full — é somado.
    mascara_repetida = df.duplicated(subset=["sku", "deposito"], keep="first")
    # Estoque negativo (ERP que vendeu acima do estoque) vale 0, com aviso — o
    # SKU continua no plano, justamente quando mais precisa de compra
    # (auditoria independente de 10/11/2026: antes a linha era recusada).
    df["_negativo"] = df["estoque_atual"].clip(upper=0)
    negativos = df.loc[(df["estoque_atual"] < 0) | (df["reservado"] < 0) | (df["em_transito"] < 0), "sku"]
    if len(negativos) and avisos is not None:
        avisos.append(
            f"{nome_planilha}: estoque, reservado ou em trânsito negativo considerado 0 em "
            f"{sorted(set(map(str, negativos)))} "
            "— o sistema de origem registrou mais saída do que entrada; confira esses produtos."
        )
    for coluna in ("estoque_atual", "reservado", "em_transito"):
        df[coluna] = df[coluna].clip(lower=0)
    mascara_negativos = pd.Series(False, index=df.index)

    rejeicoes_locais = _coletar_rejeicoes(
        df,
        mascara_repetida,
        nome_planilha,
        lambda linha: f"SKU {linha['sku']!r} repetido no mesmo depósito ({linha['deposito']}), linha ignorada",
    ) + _coletar_rejeicoes(
        df,
        mascara_negativos & ~mascara_repetida,
        nome_planilha,
        lambda linha: (
            f"estoque negativo (estoque_atual={linha['estoque_atual']}, reservado={linha['reservado']}, "
            f"em_transito={linha['em_transito']})"
        ),
    )
    if rejeicoes is not None:
        rejeicoes.extend(rejeicoes_locais)
    if mascara_repetida.any() and avisos is not None:
        repetidos = sorted(df.loc[mascara_repetida, "sku"].astype(str).unique())
        avisos.append(f"{nome_planilha}: linha repetida (mesmo SKU no mesmo depósito) contada uma vez só: {repetidos}")

    df = df.loc[~(mascara_repetida | mascara_negativos)].reset_index(drop=True)
    linhas_por_sku = {str(sku): [int(n) for n in grupo] for sku, grupo in df.groupby("sku")[COLUNA_LINHA]}
    resultado = _agregar_estoque_por_sku(df.drop(columns=[COLUNA_LINHA]), nome_planilha, avisos)
    resultado.attrs["linhas_por_sku"] = linhas_por_sku
    resultado.attrs["nome_planilha"] = nome_planilha
    return resultado


def ler_fornecedores(
    caminho: str | Path,
    avisos: list[str] | None = None,
    rejeicoes: list[dict] | None = None,
) -> pd.DataFrame:
    nome_planilha = _nome_para_mensagem(caminho, "fornecedores")
    df = _ler_planilha(caminho, nome_planilha)
    if avisos is not None:
        avisos.extend(df.attrs.get("avisos_leitura", []))
    df.attrs.pop("avisos_leitura", None)
    df, novos_avisos = _mapear_colunas(df, SINONIMOS_FORNECEDORES, DEFAULTS_FORNECEDORES, nome_planilha)
    if avisos is not None:
        avisos.extend(novos_avisos)

    # `lead_time_maximo_dias` ausente copia o próprio `lead_time_dias` da
    # linha (pior caso = caso normal, já que não há dado melhor) — usado só
    # pelo método de fallback do estoque de segurança calculado quando o SKU
    # tem pouco histórico de venda (ver analysis.py, Fase 1 item 5).
    if "lead_time_maximo_dias" not in df.columns and "lead_time_dias" in df.columns:
        df["lead_time_maximo_dias"] = df["lead_time_dias"]
        if avisos is not None:
            avisos.append(
                f"{nome_planilha}: coluna 'lead_time_maximo_dias' ausente — assumido igual a "
                "'lead_time_dias' (sem o pior caso real do fornecedor, o estoque de segurança "
                "calculado por fallback de pico de demanda fica MENOS conservador do que seria "
                "com o dado real — informe o lead time máximo já visto para um buffer mais seguro)"
            )

    _validar_colunas(df, FORNECEDORES_COLUNAS, nome_planilha)
    df = _converter_tipos(df, FORNECEDORES_COLUNAS, nome_planilha, rejeicoes)

    # Opcionais numéricas: ausência = 0 de frete/imposto (custo já "posto") e
    # caixa de 1 unidade (sem restrição de embalagem).
    for coluna, padrao in (
        ("frete_unitario", 0.0),
        ("impostos_percentual", 0.0),
        ("multiplo_caixa", 1),
        ("prazo_pagamento_dias", 0),
    ):
        if coluna in df.columns:
            convertido = pd.to_numeric(_parse_numero_br(df[coluna]), errors="coerce").fillna(padrao)
            df[coluna] = (
                convertido.round().astype("int64")
                if coluna in ("multiplo_caixa", "prazo_pagamento_dias")
                else convertido.astype("float64")
            )
        else:
            df[coluna] = padrao

    # Regras de valor por linha: um fornecedor com dado impossível sai da
    # análise (com motivo), os outros fornecedores e SKUs seguem.
    regras = (
        (df["lead_time_dias"] <= 0, "lead_time_dias deve ser maior que zero"),
        (df["quantidade_minima_pedido"] <= 0, "quantidade_minima_pedido deve ser maior que zero"),
        (df["custo_unitario"] <= 0, "custo_unitario deve ser maior que zero"),
        (df["multiplo_caixa"] <= 0, "multiplo_caixa deve ser 1 ou mais"),
        (df["frete_unitario"] < 0, "frete_unitario não pode ser negativo"),
        (df["impostos_percentual"] < 0, "impostos_percentual não pode ser negativo"),
        (df["prazo_pagamento_dias"] < 0, "prazo_pagamento_dias não pode ser negativo"),
    )
    invalidas = pd.Series(False, index=df.index)
    for mascara, motivo in regras:
        _registrar_rejeicoes(
            df,
            mascara & ~invalidas,
            nome_planilha,
            lambda linha, m=motivo: f"{m} (valor: {linha[m.split()[0]]})",
            rejeicoes,
        )
        invalidas |= mascara
    df = df.loc[~invalidas].drop(columns=[COLUNA_LINHA], errors="ignore").reset_index(drop=True)
    df.attrs["nome_planilha"] = nome_planilha
    return df


def _mensagem_sem_vendas(nome_planilha: str, rejeicoes: list[dict], avisos: list[str]) -> str:
    """Nenhuma venda válida sobrou: em vez de seguir até a conta (o que dava
    erro 500), diz quantas linhas foram recusadas e os motivos mais comuns."""
    da_planilha = [r for r in rejeicoes if r["planilha"] == nome_planilha]
    if not da_planilha:
        cancelados = next((a for a in avisos if "excluído" in a and nome_planilha in a), None)
        if cancelados:
            return f"{nome_planilha}: nenhuma venda confirmada para analisar — {cancelados.split(': ', 1)[-1]}"
        return f"{nome_planilha}: nenhuma linha de venda encontrada — o arquivo tem só o cabeçalho ou está vazio."
    contagem: dict[str, int] = {}
    for r in da_planilha:
        motivo = re.sub(r"\(.*?\)|'[^']*'|: .*", "", r["motivo"]).strip() or r["motivo"]
        contagem[motivo] = contagem.get(motivo, 0) + 1
    exemplos = "; ".join(
        f"{n} linha(s) com {m} (ex.: linha {next(r['linha'] for r in da_planilha if r['motivo'].startswith(m))}: "
        f"{next(r['motivo'] for r in da_planilha if r['motivo'].startswith(m))})"
        for m, n in sorted(contagem.items(), key=lambda x: -x[1])[:3]
    )
    dica = ""
    if any("canal desconhecido" in r["motivo"] for r in da_planilha):
        dica = (
            f" Canais aceitos: {', '.join(sorted(_canais_validos_configurados()))} — para outro canal, "
            "configure CANAIS_VALIDOS_EXTRA."
        )
    return (
        f"{nome_planilha}: nenhuma venda válida para analisar — todas as {len(da_planilha)} linhas foram "
        f"recusadas. Motivos: {exemplos}.{dica}"
    )


@dataclass
class DadosCarregados:
    vendas: pd.DataFrame
    estoque: pd.DataFrame
    fornecedores: pd.DataFrame
    avisos: list[str] = field(default_factory=list)
    linhas_rejeitadas: list[dict] = field(default_factory=list)


def carregar_dados(
    caminho_vendas: str | Path,
    caminho_estoque: str | Path,
    caminho_fornecedores: str | Path,
) -> DadosCarregados:
    """Lê e valida as 3 planilhas, verificando também a consistência entre elas.
    Tolera nomes de coluna alternativos e formatos numéricos/data comuns — o que
    foi mapeado ou assumido fica em `avisos`, para transparência com o usuário.
    """
    avisos: list[str] = []
    rejeicoes: list[dict] = []
    vendas = ler_vendas(caminho_vendas, avisos, rejeicoes)
    if vendas.empty:
        raise SchemaError(_mensagem_sem_vendas(vendas.attrs.get("nome_planilha", "vendas.csv"), rejeicoes, avisos))
    amanha = pd.Timestamp.today().normalize() + pd.Timedelta(days=1)
    n_futuras = int((vendas["data"] > amanha).sum())
    if n_futuras:
        avisos.append(
            f"{vendas.attrs.get('nome_planilha', 'vendas.csv')}: {n_futuras} venda(s) com data no futuro (a mais "
            f"distante em {vendas['data'].max():%d/%m/%Y}). A análise usa a última data da planilha como 'hoje' — "
            "confira se a data do computador e as datas da planilha estão certas."
        )
    estoque = ler_estoque(caminho_estoque, avisos, rejeicoes)
    if estoque.empty:
        raise SchemaError(
            f"{estoque.attrs.get('nome_planilha', 'estoque.csv')}: nenhum produto na planilha de estoque "
            "(só o cabeçalho, ou todas as linhas recusadas) — não há o que analisar."
        )
    fornecedores = ler_fornecedores(caminho_fornecedores, avisos, rejeicoes)

    # SKU do estoque sem nenhum fornecedor válido: antes derrubava a base
    # inteira (SchemaError). Agora só ele sai da análise de reposição — vira
    # rejeição com a linha do estoque e o motivo — e os outros SKUs seguem.
    skus_fornecedores = set(fornecedores["sku"])
    sem_fornecedor = sorted(set(estoque["sku"]) - skus_fornecedores)
    if sem_fornecedor:
        nome_estoque = estoque.attrs.get("nome_planilha", "estoque.csv")
        nome_forn = fornecedores.attrs.get("nome_planilha", "fornecedores.csv")
        linhas_por_sku = estoque.attrs.get("linhas_por_sku", {})
        for sku in sem_fornecedor:
            for numero in linhas_por_sku.get(str(sku), [None]):
                rejeicoes.append(
                    {
                        "planilha": nome_estoque,
                        "linha": numero,
                        "motivo": f"SKU {sku!r} sem fornecedor válido em {nome_forn} — fora da sugestão de compra",
                        "dados": {"sku": str(sku)},
                    }
                )
        avisos.append(
            f"{len(sem_fornecedor)} SKU(s) sem fornecedor válido cadastrado em {nome_forn} ficaram fora da "
            f"análise de reposição: {sem_fornecedor}. Cadastre um fornecedor para que o Alfred calcule a compra."
        )
        attrs = dict(estoque.attrs)
        estoque = estoque.loc[~estoque["sku"].isin(sem_fornecedor)].reset_index(drop=True)
        estoque.attrs.update(attrs)
        if estoque.empty:
            # Nenhum produto sobrou para analisar: dizer por quê, em vez de
            # devolver uma análise vazia ("De 0 SKUs...").
            motivos_forn = sorted({r["motivo"] for r in rejeicoes if r["planilha"] == nome_forn})[:3]
            detalhe = f" Linhas de fornecedor recusadas: {'; '.join(motivos_forn)}." if motivos_forn else ""
            raise SchemaError(
                f"{nome_forn}: nenhum produto do estoque tem fornecedor válido, então não há o que analisar.{detalhe}"
            )
    skus_estoque = set(estoque["sku"])

    # analysis.analisar_skus percorre o estoque (não as vendas) para decidir
    # quais SKUs entram na análise — um SKU que só existe em vendas.csv (sem
    # linha em estoque.csv) nunca aparece em lugar nenhum do resultado, sem
    # nenhum erro nem aviso. Isso contraria o princípio deste módulo de
    # sempre reportar o que está sendo descartado/assumido — por isso
    # qualquer SKU assim vira aviso aqui, mesmo não sendo um erro de schema
    # (pode ser um produto descontinuado, cuja venda histórica ainda importa
    # saber, mesmo sem reposição possível).
    skus_vendas = set(vendas["sku"])
    vendas_sem_estoque = skus_vendas - skus_estoque - set(sem_fornecedor)
    if vendas_sem_estoque:
        avisos.append(
            f"{vendas.attrs.get('nome_planilha', 'vendas.csv')}: SKU(s) "
            f"{sorted(vendas_sem_estoque)} não aparecem em {estoque.attrs.get('nome_planilha', 'estoque.csv')} "
            "— essas vendas existem no "
            "histórico, mas ficam de fora da análise de reposição (cobertura, ponto de pedido, "
            "sugestão de compra), porque não há como calcular estoque/ponto de pedido para um SKU "
            "sem linha na planilha de estoque."
        )

    if rejeicoes:
        avisos.append(
            f"{len(rejeicoes)} linha(s) com dado inválido foram ignoradas na importação "
            "(veja o relatório de rejeições para o motivo de cada uma) — as demais linhas "
            "de cada planilha foram processadas normalmente."
        )

    return DadosCarregados(
        vendas=vendas,
        estoque=estoque,
        fornecedores=fornecedores,
        avisos=avisos,
        linhas_rejeitadas=rejeicoes,
    )
