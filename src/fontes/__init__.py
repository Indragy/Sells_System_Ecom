"""De onde vêm os dados do Alfred.

`FonteDeDados` é o contrato: qualquer origem (planilha enviada, API do
Mercado Livre, da Shopee, do UpSeller) entrega as MESMAS três tabelas
canônicas — vendas, estoque por depósito e fornecedores — e passa pela
MESMA validação de `ingest.py` (linhas rejeitadas com motivo, deduplicação,
soma de depósitos, Full). Assim o cálculo nunca sabe nem depende da origem.

Implementações:
- `FontePlanilhas` (1ª, em produção): os 3 arquivos enviados pelo usuário;
- `fontes.marketplaces`: adaptadores de API (testados contra respostas
  simuladas da documentação oficial; validação com conta real pendente).
"""

from __future__ import annotations

import io
from typing import Protocol, runtime_checkable

import pandas as pd

from ingest import DadosCarregados, carregar_dados


@runtime_checkable
class FonteDeDados(Protocol):
    """Origem dos dados de UMA empresa."""

    nome: str

    def carregar(self) -> DadosCarregados:
        """Devolve vendas, estoque e fornecedores já validados."""
        ...


class FontePlanilhas:
    """As 3 planilhas (.csv/.xlsx) enviadas pelo usuário — caminhos de arquivo
    ou buffers em memória com `.name` igual ao nome original do upload."""

    nome = "planilhas"

    def __init__(self, vendas, estoque, fornecedores) -> None:
        self._arquivos = (vendas, estoque, fornecedores)

    def carregar(self) -> DadosCarregados:
        return carregar_dados(*self._arquivos)


def _tabela_como_arquivo(tabela: pd.DataFrame, nome: str) -> io.BytesIO:
    buffer = io.BytesIO(tabela.to_csv(index=False).encode("utf-8"))
    buffer.name = nome
    return buffer


def carregar_tabelas_canonicas(
    vendas: pd.DataFrame,
    estoque: pd.DataFrame,
    fornecedores,
    origem: str,
) -> DadosCarregados:
    """Para fontes que não são planilha (APIs): converte as tabelas
    canônicas em arquivos em memória e passa pela mesma validação das
    planilhas — nenhuma regra de importação é duplicada por fonte.
    `fornecedores` pode ser uma tabela ou o arquivo enviado pelo usuário
    (marketplace não tem cadastro de fornecedor)."""
    arquivo_forn = (
        _tabela_como_arquivo(fornecedores, "fornecedores.csv")
        if isinstance(fornecedores, pd.DataFrame)
        else fornecedores
    )
    return carregar_dados(
        _tabela_como_arquivo(vendas, f"vendas_{origem}.csv"),
        _tabela_como_arquivo(estoque, f"estoque_{origem}.csv"),
        arquivo_forn,
    )
