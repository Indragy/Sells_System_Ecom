"""Peças comuns aos adaptadores de marketplace: transporte HTTP trocável
(para testes de contrato sem rede), limite de taxa com retentativa em 429,
renovação de token OAuth em 401 e mapeamento de SKU do anúncio para o SKU
interno da empresa.

AVISO DE ESCOPO (sem maquiagem): os nomes de endpoint e de campo dos
adaptadores seguem a documentação oficial pública conhecida, mas NÃO foram
conferidos contra a versão atual da documentação nesta entrega (a rede do
ambiente de desenvolvimento não alcançava os portais de desenvolvedor) nem
contra uma conta real. Antes de vender a integração: conferir cada campo
marcado em `CAMPOS_*` com a documentação do dia e rodar com uma conta real.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field

import pandas as pd


class IntegracaoIndisponivel(RuntimeError):
    """A integração não pode ser usada (sem documentação conferida, sem
    credencial ou recusada pelo marketplace)."""


class ErroMarketplace(RuntimeError):
    pass


@dataclass
class Resposta:
    status: int
    cabecalhos: dict
    corpo: object


Transporte = Callable[[str, str, dict, dict, object], Resposta]


def transporte_urllib(metodo: str, url: str, params: dict, cabecalhos: dict, corpo: object) -> Resposta:
    """Transporte real (sem dependência extra). Testes usam um transporte falso."""
    if params:
        url = f"{url}?{urllib.parse.urlencode(params, doseq=True)}"
    dados = json.dumps(corpo).encode("utf-8") if corpo is not None else None
    pedido = urllib.request.Request(url, data=dados, headers=cabecalhos, method=metodo)  # noqa: S310 — URL fixa (https)
    try:
        with urllib.request.urlopen(pedido, timeout=20) as r:  # noqa: S310 — URL fixa do marketplace (https)
            return Resposta(r.status, dict(r.headers), json.loads(r.read().decode("utf-8") or "null"))
    except urllib.error.HTTPError as exc:
        texto = exc.read().decode("utf-8", "replace")
        try:
            corpo_erro = json.loads(texto)
        except ValueError:
            corpo_erro = {"erro": texto[:300]}
        return Resposta(exc.code, dict(exc.headers or {}), corpo_erro)


@dataclass
class Credenciais:
    """Token OAuth da empresa. `renovar` recebe o refresh_token e devolve
    (access_token, refresh_token, segundos_validade). O segredo nunca é
    registrado em log."""

    access_token: str
    refresh_token: str
    renovar: Callable[[str], tuple[str, str, int]] | None = None
    expira_em: float = 0.0

    def __repr__(self) -> str:  # nunca mostra o token
        return "Credenciais(access_token=***, refresh_token=***)"

    def renovar_agora(self) -> None:
        if self.renovar is None:
            raise IntegracaoIndisponivel("Token expirado e sem como renovar: conecte a conta de novo.")
        self.access_token, self.refresh_token, validade = self.renovar(self.refresh_token)
        self.expira_em = time.time() + validade


@dataclass
class ClienteApi:
    """Chamada com retentativa: 429/5xx esperam (Retry-After ou espera
    crescente) até `max_tentativas`; 401 renova o token uma vez."""

    base: str
    credenciais: Credenciais
    transporte: Transporte = transporte_urllib
    max_tentativas: int = 4
    espera_inicial: float = 1.0
    dormir: Callable[[float], None] = time.sleep
    chamadas: int = field(default=0, init=False)

    def cabecalhos(self) -> dict:
        return {"Authorization": f"Bearer {self.credenciais.access_token}", "Accept": "application/json"}

    def preparar(self, caminho: str, params: dict) -> tuple[str, dict, dict]:
        return self.base + caminho, dict(params), self.cabecalhos()

    def pedir(self, metodo: str, caminho: str, params: dict | None = None, corpo: object = None) -> object:
        renovou = False
        espera = self.espera_inicial
        for tentativa in range(1, self.max_tentativas + 1):
            url, p, cab = self.preparar(caminho, params or {})
            self.chamadas += 1
            r = self.transporte(metodo, url, p, cab, corpo)
            if r.status == 401 and not renovou:
                self.credenciais.renovar_agora()
                renovou = True
                continue
            if r.status == 429 or r.status >= 500:
                if tentativa == self.max_tentativas:
                    break
                retry_after = r.cabecalhos.get("Retry-After") or r.cabecalhos.get("retry-after")
                self.dormir(float(retry_after) if retry_after else espera)
                espera *= 2
                continue
            if r.status >= 400:
                raise ErroMarketplace(f"{metodo} {caminho} recusado ({r.status})")
            return r.corpo
        raise ErroMarketplace(
            f"{metodo} {caminho}: limite de requisições/instabilidade após {self.max_tentativas} tentativas"
        )


class MapaSku:
    """SKU do anúncio (ou da variação) -> SKU interno usado nas planilhas de
    estoque e fornecedores. Sem mapa, usa o próprio SKU do anúncio. Anúncio
    sem SKU nenhum fica de fora e é reportado em `sem_sku`."""

    def __init__(self, mapa: dict[str, str] | None = None) -> None:
        self._mapa = {str(k).strip(): str(v).strip() for k, v in (mapa or {}).items()}
        self.sem_sku: list[str] = []

    @classmethod
    def de_planilha(cls, tabela: pd.DataFrame) -> MapaSku:
        """Planilha com colunas `sku_marketplace` e `sku`."""
        return cls(dict(zip(tabela["sku_marketplace"].astype(str), tabela["sku"].astype(str), strict=True)))

    def interno(self, sku_marketplace: object, referencia: str) -> str | None:
        texto = "" if sku_marketplace is None else str(sku_marketplace).strip()
        if not texto:
            self.sem_sku.append(referencia)
            return None
        return self._mapa.get(texto, texto)


COLUNAS_VENDAS = ["data", "id_pedido", "sku", "canal", "quantidade", "preco_unitario", "status_pedido"]
COLUNAS_ESTOQUE = ["sku", "produto", "estoque_atual", "deposito", "tipo_deposito", "categoria"]
