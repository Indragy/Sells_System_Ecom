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


def _ler_planilha(caminho, nome_planilha: str) -> pd.DataFrame:
    """Lê `caminho` (um path de arquivo real, ou um buffer em memória com o
    atributo `.name` setado para o nome original do upload) como .csv ou
    Excel (.xlsx/.xls), decidindo pela extensão do nome do arquivo. Mantém a
    mesma tolerância de sempre para tudo que vem depois (sinônimos de coluna,
    números/datas em formato brasileiro etc.) — só a leitura bruta muda.
    """
    nome_arquivo = getattr(caminho, "name", None) or str(caminho)
    sufixo = Path(nome_arquivo).suffix.lower()
    if sufixo in _EXTENSOES_EXCEL:
        try:
            return pd.read_excel(caminho)
        except ImportError as exc:
            raise SchemaError(
                f"{nome_planilha}: para ler arquivos Excel (.xlsx/.xls) é necessário o pacote "
                "'openpyxl' instalado no servidor."
            ) from exc
    return pd.read_csv(caminho)


def extrair_arquivos_zip(dados: bytes, limite_bytes_por_arquivo: int) -> dict[str, bytes]:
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

    extraidos: dict[str, bytes] = {}
    with zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            nome_base = Path(info.filename).name
            if not nome_base or nome_base.startswith((".", "_")):
                continue
            sufixo = Path(nome_base).suffix.lower()
            if sufixo not in _EXTENSOES_TABELA:
                continue
            if info.file_size > limite_bytes_por_arquivo:
                raise SchemaError(
                    f"'{nome_base}' dentro do .zip tem {info.file_size / (1024 * 1024):.1f}MB, "
                    f"acima do limite de {limite_bytes_por_arquivo // (1024 * 1024)}MB por arquivo."
                )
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
CANAIS_VALIDOS = {"Mercado Livre", "Shopee", "TikTok Shop", "Amazon"}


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
}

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
    "deposito": {"deposito", "armazem", "local_estoque", "warehouse", "centro_distribuicao"},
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
}

# Colunas OPCIONAIS da Fase 2 (previsão de demanda — ver src/forecast.py).
# Ficam em dicionários separados dos sinônimos acima de propósito:
# `identificar_planilha_por_conteudo` exige que um arquivo cubra metade das
# colunas de cada schema — somar colunas opcionais novas aos schemas
# mudaria esse limiar e poderia passar a recusar planilhas que hoje são
# reconhecidas. Ausentes, nenhuma delas muda nada no resultado: a previsão
# simplesmente não aplica o componente correspondente (sem efeito de
# promoção inventado, sem dia de ruptura marcado, sazonalidade herdada do
# agregado da loja em vez da categoria).
SINONIMOS_VENDAS_OPCIONAIS: dict[str, set[str]] = {
    # Dia/linha vendida sob promoção. Base para estimar o lift de promoção.
    "em_promocao": {"em_promocao", "promocao", "promo", "em_promo", "flag_promocao", "promocional"},
    # Dia em que o SKU estava SEM estoque (venda zero ou baixa por falta de
    # produto, não por falta de demanda) — dado censurado na previsão.
    "em_ruptura": {"em_ruptura", "ruptura", "sem_estoque", "stockout", "falta_estoque"},
}

SINONIMOS_ESTOQUE_OPCIONAIS: dict[str, set[str]] = {
    # Usada para herdar sazonalidade/lift de promoção quando o SKU tem pouco
    # histórico próprio.
    "categoria": {"categoria", "category", "categoria_produto", "familia", "grupo", "departamento", "linha_produto"},
}

# Promoções PLANEJADAS informadas pelo comprador (arquivo opcional
# promocoes_planejadas.csv). Cada linha vale para um SKU OU para uma
# categoria inteira, num intervalo de datas inclusivo.
SINONIMOS_PROMOCOES_PLANEJADAS: dict[str, set[str]] = {
    "sku": SINONIMOS_VENDAS["sku"],
    "categoria": SINONIMOS_ESTOQUE_OPCIONAIS["categoria"],
    "data_inicio": {"data_inicio", "inicio", "data_de_inicio", "dt_inicio", "inicio_promocao"},
    "data_fim": {"data_fim", "fim", "data_de_fim", "dt_fim", "fim_promocao", "data_final"},
    "descricao": {"descricao", "nome", "nome_promocao", "campanha", "observacao"},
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
DEFAULTS_ESTOQUE = {"deposito": "Não informado"}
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
    except Exception:
        return None

    colunas = {_normalizar_nome(c) for c in df.columns}
    pontuacoes = {rotulo: _pontuar_schema(colunas, s) for rotulo, s in _ESQUEMAS_CONHECIDOS.items()}

    melhor_rotulo = max(pontuacoes, key=pontuacoes.get)
    melhor_pontos = pontuacoes[melhor_rotulo]
    minimo_necessario = len(_ESQUEMAS_CONHECIDOS[melhor_rotulo]) / 2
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


def _parse_booleano_opcional(serie: pd.Series) -> tuple[pd.Series, int]:
    """Como `_parse_booleano_pt`, mas para colunas OPCIONAIS da previsão
    (`em_promocao`, `em_ruptura`): célula vazia vira False (o caso comum —
    só os dias marcados são preenchidos) e um valor não reconhecido vira
    <NA> ("não sei") em vez de derrubar o arquivo ou a linha — a venda
    continua valendo; só o marcador é ignorado. Devolve também quantos
    valores não foram reconhecidos, para virar aviso."""

    def _converter(valor: object):
        if isinstance(valor, bool):
            return valor
        if valor is None or pd.isna(valor) or str(valor).strip() == "":
            return False
        texto = _normalizar_nome(str(valor))
        if texto in VALORES_VERDADEIROS_PT:
            return True
        if texto in VALORES_FALSOS_PT:
            return False
        return pd.NA

    convertido = serie.map(_converter).astype("boolean")
    nao_reconhecidos = int(convertido.isna().sum())
    return convertido, nao_reconhecidos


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
        resultado.loc[ano_primeiro] = pd.to_datetime(
            textos[ano_primeiro], format="ISO8601", errors="raise"
        )
    if (~ano_primeiro).any():
        resultado.loc[~ano_primeiro] = pd.to_datetime(
            textos[~ano_primeiro], dayfirst=True, errors="raise", format="mixed"
        )
    return resultado


def _validar_colunas(df: pd.DataFrame, esperado: dict[str, str], nome_planilha: str) -> None:
    faltando = [c for c in esperado if c not in df.columns]
    if faltando:
        raise SchemaError(
            f"{nome_planilha}: colunas obrigatórias ausentes: {faltando}. "
            f"Colunas encontradas: {list(df.columns)}"
        )


def _converter_tipos(df: pd.DataFrame, esperado: dict[str, str], nome_planilha: str) -> pd.DataFrame:
    df = df.copy()
    for coluna, tipo in esperado.items():
        try:
            if tipo == "datetime64[ns]":
                df[coluna] = _parse_data_tolerante(df[coluna])
            elif tipo == "string":
                df[coluna] = df[coluna].astype("string").str.strip()
            elif tipo == "bool":
                df[coluna] = _parse_booleano_pt(df[coluna]).astype("bool")
            elif tipo in ("float64", "int64", "Int64"):
                df[coluna] = _parse_numero_br(df[coluna]).astype(tipo)
            else:
                df[coluna] = df[coluna].astype(tipo)
        except (ValueError, TypeError) as exc:
            raise SchemaError(
                f"{nome_planilha}: coluna '{coluna}' não pôde ser convertida para {tipo}: {exc}"
            ) from exc
    return df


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

    status_normalizado = (
        df["status_normalizado"] if "status_normalizado" in df.columns else _status_normalizado(df)
    )
    mascara_valida = status_normalizado.isin(STATUS_VENDA_VALIDOS_NORMALIZADOS)

    n_excluidos = int((~mascara_valida).sum())
    if n_excluidos > 0 and avisos is not None:
        status_excluidos = sorted(df.loc[~mascara_valida, "status_pedido"].astype(str).unique())
        avisos.append(
            f"vendas.csv: {n_excluidos} pedido(s) excluído(s) do faturamento e da velocidade de "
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
    O número da linha reportado conta o cabeçalho como linha 1 (como numa
    planilha aberta no Excel): a primeira linha de dado é a linha 2."""
    rejeicoes = []
    for idx in df.index[mascara_invalida]:
        linha = df.loc[idx]
        rejeicoes.append(
            {
                "planilha": nome_planilha,
                "linha": int(idx) + 2,
                "motivo": motivo_por_linha(linha),
                "dados": {str(chave): str(valor) for chave, valor in linha.items()},
            }
        )
    return rejeicoes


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
    df = _ler_planilha(caminho, "vendas.csv")
    df, novos_avisos = _mapear_colunas(df, SINONIMOS_VENDAS | SINONIMOS_VENDAS_OPCIONAIS, None, "vendas.csv")
    if avisos is not None:
        avisos.extend(novos_avisos)

    _validar_colunas(df, VENDAS_COLUNAS, "vendas.csv")
    df = _converter_tipos(df, VENDAS_COLUNAS, "vendas.csv")

    for coluna in SINONIMOS_VENDAS_OPCIONAIS:
        if coluna in df.columns:
            df[coluna], nao_reconhecidos = _parse_booleano_opcional(df[coluna])
            if nao_reconhecidos and avisos is not None:
                avisos.append(
                    f"vendas.csv: {nao_reconhecidos} valor(es) não reconhecido(s) na coluna "
                    f"'{coluna}' — tratados como 'não informado' (a venda da linha continua "
                    "valendo; só esse marcador é ignorado na previsão)"
                )

    canais_validos = _canais_validos_configurados()
    mascara_canal_invalido = ~df["canal"].isin(canais_validos)
    mascara_qtd_negativa = df["quantidade"] < 0
    mascara_preco_negativo = df["preco_unitario"] < 0

    rejeicoes_locais = (
        _coletar_rejeicoes(
            df, mascara_canal_invalido, "vendas.csv", lambda linha: f"canal desconhecido: {linha['canal']!r}"
        )
        + _coletar_rejeicoes(
            df, mascara_qtd_negativa, "vendas.csv", lambda linha: f"quantidade negativa: {linha['quantidade']}"
        )
        + _coletar_rejeicoes(
            df,
            mascara_preco_negativo,
            "vendas.csv",
            lambda linha: f"preco_unitario negativo: {linha['preco_unitario']}",
        )
    )
    if rejeicoes is not None:
        rejeicoes.extend(rejeicoes_locais)

    mascara_invalida = mascara_canal_invalido | mascara_qtd_negativa | mascara_preco_negativo
    df = df.loc[~mascara_invalida].reset_index(drop=True)

    df["status_normalizado"] = _status_normalizado(df)
    return df


def ler_vendas(
    caminho: str | Path,
    avisos: list[str] | None = None,
    rejeicoes: list[dict] | None = None,
) -> pd.DataFrame:
    df = ler_vendas_completa(caminho, avisos, rejeicoes)
    df = _filtrar_pedidos_validos(df, avisos)
    return df.drop(columns=["status_normalizado"])


def ler_estoque(
    caminho: str | Path,
    avisos: list[str] | None = None,
    rejeicoes: list[dict] | None = None,
) -> pd.DataFrame:
    df = _ler_planilha(caminho, "estoque.csv")
    df, novos_avisos = _mapear_colunas(
        df, SINONIMOS_ESTOQUE | SINONIMOS_ESTOQUE_OPCIONAIS, DEFAULTS_ESTOQUE, "estoque.csv"
    )
    if avisos is not None:
        avisos.extend(novos_avisos)

    # `estoque_minimo` ausente vira pd.NA (nunca 0): 0 é uma decisão do
    # usuário ("não quero buffer neste SKU"), NA é "o usuário não informou
    # nada" — só o segundo caso faz `analysis.analisar_skus` calcular um
    # estoque de segurança estatístico/fallback em vez de usar um override
    # manual (Fase 1, item 5). Fora do dict genérico de DEFAULTS_ESTOQUE
    # porque o valor não é uma constante simples (é "ausente", não um
    # valor-padrão de negócio).
    if "estoque_minimo" not in df.columns:
        df["estoque_minimo"] = pd.NA
        if avisos is not None:
            avisos.append(
                "estoque.csv: coluna 'estoque_minimo' ausente — o Alfred vai calcular um valor "
                "estatisticamente para cada SKU em vez de assumir 0 (ver 'estoque_minimo_origem' "
                "no resultado da análise)"
            )

    _validar_colunas(df, ESTOQUE_COLUNAS, "estoque.csv")
    df = _converter_tipos(df, ESTOQUE_COLUNAS, "estoque.csv")

    if "categoria" in df.columns:
        # Célula vazia = SKU sem categoria (<NA>): a previsão herda do
        # agregado da loja para esse SKU, nunca de uma categoria inventada.
        categoria = df["categoria"].astype("string").str.strip()
        df["categoria"] = categoria.mask(categoria == "", pd.NA)

    # SKU duplicado mantém a primeira ocorrência (duplicated() sem keep=
    # explícito já marca só a(s) ocorrência(s) seguinte(s) como True) — a
    # análise por SKU exige um estoque único por SKU, mas descartar o
    # arquivo inteiro por isso jogaria fora linhas perfeitamente válidas.
    mascara_sku_duplicado = df["sku"].duplicated()
    mascara_estoque_negativo = df["estoque_atual"] < 0

    rejeicoes_locais = _coletar_rejeicoes(
        df, mascara_sku_duplicado, "estoque.csv", lambda linha: f"SKU duplicado, linha ignorada: {linha['sku']!r}"
    ) + _coletar_rejeicoes(
        df,
        mascara_estoque_negativo,
        "estoque.csv",
        lambda linha: f"estoque_atual negativo: {linha['estoque_atual']}",
    )
    if rejeicoes is not None:
        rejeicoes.extend(rejeicoes_locais)

    mascara_invalida = mascara_sku_duplicado | mascara_estoque_negativo
    df = df.loc[~mascara_invalida].reset_index(drop=True)

    return df


def ler_fornecedores(caminho: str | Path, avisos: list[str] | None = None) -> pd.DataFrame:
    df = _ler_planilha(caminho, "fornecedores.csv")
    df, novos_avisos = _mapear_colunas(df, SINONIMOS_FORNECEDORES, DEFAULTS_FORNECEDORES, "fornecedores.csv")
    if avisos is not None:
        avisos.extend(novos_avisos)

    # `lead_time_maximo_dias` ausente copia o próprio `lead_time_dias` da
    # linha (pior caso = caso normal, já que não há dado melhor) — usado só
    # pelo método de fallback do estoque de segurança calculado quando o SKU
    # tem pouco histórico de venda (ver analysis.py, Fase 1 item 5). Fora do
    # dict genérico de DEFAULTS_FORNECEDORES porque o valor-padrão não é uma
    # constante: depende de outra coluna da própria linha.
    if "lead_time_maximo_dias" not in df.columns:
        df["lead_time_maximo_dias"] = df["lead_time_dias"]
        if avisos is not None:
            avisos.append(
                "fornecedores.csv: coluna 'lead_time_maximo_dias' ausente — assumido igual a "
                "'lead_time_dias' (sem o pior caso real do fornecedor, o estoque de segurança "
                "calculado por fallback de pico de demanda fica MENOS conservador do que seria "
                "com o dado real — informe o lead time máximo já visto para um buffer mais seguro)"
            )

    _validar_colunas(df, FORNECEDORES_COLUNAS, "fornecedores.csv")
    df = _converter_tipos(df, FORNECEDORES_COLUNAS, "fornecedores.csv")

    if (df["lead_time_dias"] <= 0).any():
        raise SchemaError("fornecedores.csv: lead_time_dias deve ser positivo.")
    if (df["quantidade_minima_pedido"] <= 0).any():
        raise SchemaError("fornecedores.csv: quantidade_minima_pedido deve ser positiva.")
    if (df["custo_unitario"] <= 0).any():
        raise SchemaError("fornecedores.csv: custo_unitario deve ser positivo.")

    return df


def ler_promocoes_planejadas(
    caminho: str | Path,
    avisos: list[str] | None = None,
    rejeicoes: list[dict] | None = None,
) -> pd.DataFrame:
    """Lê o arquivo OPCIONAL de promoções planejadas pelo comprador
    (promocoes_planejadas.csv): colunas `sku` e/ou `categoria`, `data_inicio`,
    `data_fim` (inclusivas) e `descricao` opcional. É a ÚNICA fonte de
    "promoção futura" que a previsão aplica — o Alfred nunca supõe uma
    promoção que o comprador não informou.

    Linha sem sku nem categoria, ou com data_fim antes de data_inicio, vira
    rejeição por linha (mesmo contrato das demais planilhas); falta das
    colunas de data é erro estrutural (SchemaError)."""
    nome = "promocoes_planejadas.csv"
    df = _ler_planilha(caminho, nome)
    df, novos_avisos = _mapear_colunas(df, SINONIMOS_PROMOCOES_PLANEJADAS, None, nome)
    if avisos is not None:
        avisos.extend(novos_avisos)

    _validar_colunas(df, {"data_inicio": "datetime64[ns]", "data_fim": "datetime64[ns]"}, nome)
    if "sku" not in df.columns and "categoria" not in df.columns:
        raise SchemaError(f"{nome}: informe a coluna 'sku' ou 'categoria' (ou ambas).")

    for coluna in ("sku", "categoria", "descricao"):
        if coluna not in df.columns:
            df[coluna] = pd.NA
        texto = df[coluna].astype("string").str.strip()
        df[coluna] = texto.mask(texto == "", pd.NA)

    df = _converter_tipos(df, {"data_inicio": "datetime64[ns]", "data_fim": "datetime64[ns]"}, nome)

    mascara_sem_alvo = df["sku"].isna() & df["categoria"].isna()
    mascara_datas_invertidas = df["data_fim"] < df["data_inicio"]
    rejeicoes_locais = _coletar_rejeicoes(
        df, mascara_sem_alvo, nome, lambda linha: "linha sem sku nem categoria"
    ) + _coletar_rejeicoes(
        df,
        mascara_datas_invertidas & ~mascara_sem_alvo,
        nome,
        lambda linha: f"data_fim ({linha['data_fim'].date()}) anterior a data_inicio ({linha['data_inicio'].date()})",
    )
    if rejeicoes is not None:
        rejeicoes.extend(rejeicoes_locais)

    df = df.loc[~(mascara_sem_alvo | mascara_datas_invertidas)].reset_index(drop=True)
    return df[["sku", "categoria", "data_inicio", "data_fim", "descricao"]]


@dataclass
class DadosCarregados:
    vendas: pd.DataFrame
    estoque: pd.DataFrame
    fornecedores: pd.DataFrame
    avisos: list[str] = field(default_factory=list)
    linhas_rejeitadas: list[dict] = field(default_factory=list)
    # Opcional (Fase 2): promoções planejadas pelo comprador. None quando o
    # arquivo não foi enviado — a previsão então não aplica nenhum lift.
    promocoes_planejadas: pd.DataFrame | None = None


def carregar_dados(
    caminho_vendas: str | Path,
    caminho_estoque: str | Path,
    caminho_fornecedores: str | Path,
    caminho_promocoes_planejadas: str | Path | None = None,
) -> DadosCarregados:
    """Lê e valida as 3 planilhas, verificando também a consistência entre elas.
    Tolera nomes de coluna alternativos e formatos numéricos/data comuns — o que
    foi mapeado ou assumido fica em `avisos`, para transparência com o usuário.
    """
    avisos: list[str] = []
    rejeicoes: list[dict] = []
    vendas = ler_vendas(caminho_vendas, avisos, rejeicoes)
    estoque = ler_estoque(caminho_estoque, avisos, rejeicoes)
    fornecedores = ler_fornecedores(caminho_fornecedores, avisos)
    promocoes_planejadas = (
        ler_promocoes_planejadas(caminho_promocoes_planejadas, avisos, rejeicoes)
        if caminho_promocoes_planejadas is not None
        else None
    )

    skus_estoque = set(estoque["sku"])
    skus_fornecedores = set(fornecedores["sku"])
    sem_fornecedor = skus_estoque - skus_fornecedores
    if sem_fornecedor:
        raise SchemaError(
            f"Existem SKUs no estoque sem nenhum fornecedor cadastrado: {sorted(sem_fornecedor)}"
        )

    # analysis.analisar_skus percorre o estoque (não as vendas) para decidir
    # quais SKUs entram na análise — um SKU que só existe em vendas.csv (sem
    # linha em estoque.csv) nunca aparece em lugar nenhum do resultado, sem
    # nenhum erro nem aviso. Isso contraria o princípio deste módulo de
    # sempre reportar o que está sendo descartado/assumido — por isso
    # qualquer SKU assim vira aviso aqui, mesmo não sendo um erro de schema
    # (pode ser um produto descontinuado, cuja venda histórica ainda importa
    # saber, mesmo sem reposição possível).
    skus_vendas = set(vendas["sku"])
    vendas_sem_estoque = skus_vendas - skus_estoque
    if vendas_sem_estoque:
        avisos.append(
            "vendas.csv: SKU(s) "
            f"{sorted(vendas_sem_estoque)} não aparecem em estoque.csv — essas vendas existem no "
            "histórico, mas ficam de fora da análise de reposição (cobertura, ponto de pedido, "
            "sugestão de compra), porque não há como calcular estoque/ponto de pedido para um SKU "
            "sem linha em estoque.csv."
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
        promocoes_planejadas=promocoes_planejadas,
    )
