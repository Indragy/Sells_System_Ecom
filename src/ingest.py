"""
Ingestão e validação das 3 planilhas de entrada (vendas, estoque, fornecedores).

Responsabilidade única deste módulo: ler os CSVs com pandas, garantir que as
colunas obrigatórias existem, converter tipos e devolver DataFrames limpos.
Nenhuma regra de negócio (cálculo de velocidade, cobertura, sugestão de
compra etc.) vive aqui — isso é responsabilidade de `analysis.py`.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd


class SchemaError(Exception):
    """Levantado quando uma planilha não tem as colunas/tipos esperados."""


# Colunas obrigatórias e o tipo-alvo de cada uma, por planilha.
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
    "estoque_minimo": "int64",
    "deposito": "string",
}

FORNECEDORES_COLUNAS = {
    "sku": "string",
    "fornecedor": "string",
    "lead_time_dias": "int64",
    "quantidade_minima_pedido": "int64",
    "custo_unitario": "float64",
    "ativo": "bool",
}

CANAIS_VALIDOS = {"Mercado Livre", "Shopee"}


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
                df[coluna] = pd.to_datetime(df[coluna], errors="raise")
            elif tipo == "string":
                df[coluna] = df[coluna].astype("string").str.strip()
            elif tipo == "bool":
                df[coluna] = df[coluna].astype("bool")
            else:
                df[coluna] = df[coluna].astype(tipo)
        except (ValueError, TypeError) as exc:
            raise SchemaError(
                f"{nome_planilha}: coluna '{coluna}' não pôde ser convertida para {tipo}: {exc}"
            ) from exc
    return df


def ler_vendas(caminho: str | Path) -> pd.DataFrame:
    df = pd.read_csv(caminho)
    _validar_colunas(df, VENDAS_COLUNAS, "vendas.csv")
    df = _converter_tipos(df, VENDAS_COLUNAS, "vendas.csv")

    if (df["quantidade"] < 0).any():
        raise SchemaError("vendas.csv: existem quantidades negativas.")
    if (df["preco_unitario"] < 0).any():
        raise SchemaError("vendas.csv: existem preços unitários negativos.")

    canais_invalidos = set(df["canal"].unique()) - CANAIS_VALIDOS
    if canais_invalidos:
        raise SchemaError(f"vendas.csv: canais desconhecidos: {canais_invalidos}")

    return df


def ler_estoque(caminho: str | Path) -> pd.DataFrame:
    df = pd.read_csv(caminho)
    _validar_colunas(df, ESTOQUE_COLUNAS, "estoque.csv")
    df = _converter_tipos(df, ESTOQUE_COLUNAS, "estoque.csv")

    if df["sku"].duplicated().any():
        duplicados = df.loc[df["sku"].duplicated(), "sku"].tolist()
        raise SchemaError(f"estoque.csv: SKUs duplicados (estoque é único por SKU): {duplicados}")
    if (df["estoque_atual"] < 0).any():
        raise SchemaError("estoque.csv: existem estoques negativos.")

    return df


def ler_fornecedores(caminho: str | Path) -> pd.DataFrame:
    df = pd.read_csv(caminho)
    _validar_colunas(df, FORNECEDORES_COLUNAS, "fornecedores.csv")
    df = _converter_tipos(df, FORNECEDORES_COLUNAS, "fornecedores.csv")

    if (df["lead_time_dias"] <= 0).any():
        raise SchemaError("fornecedores.csv: lead_time_dias deve ser positivo.")
    if (df["quantidade_minima_pedido"] <= 0).any():
        raise SchemaError("fornecedores.csv: quantidade_minima_pedido deve ser positiva.")
    if (df["custo_unitario"] <= 0).any():
        raise SchemaError("fornecedores.csv: custo_unitario deve ser positivo.")

    return df


@dataclass
class DadosCarregados:
    vendas: pd.DataFrame
    estoque: pd.DataFrame
    fornecedores: pd.DataFrame


def carregar_dados(
    caminho_vendas: str | Path,
    caminho_estoque: str | Path,
    caminho_fornecedores: str | Path,
) -> DadosCarregados:
    """Lê e valida as 3 planilhas, verificando também a consistência entre elas."""
    vendas = ler_vendas(caminho_vendas)
    estoque = ler_estoque(caminho_estoque)
    fornecedores = ler_fornecedores(caminho_fornecedores)

    skus_estoque = set(estoque["sku"])
    skus_fornecedores = set(fornecedores["sku"])
    sem_fornecedor = skus_estoque - skus_fornecedores
    if sem_fornecedor:
        raise SchemaError(
            f"Existem SKUs no estoque sem nenhum fornecedor cadastrado: {sorted(sem_fornecedor)}"
        )

    return DadosCarregados(vendas=vendas, estoque=estoque, fornecedores=fornecedores)
