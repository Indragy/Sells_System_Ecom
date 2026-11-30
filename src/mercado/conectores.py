"""Conectores de dados de mercado. Cada um declara de qual módulo do
pipeline é, qual fonte usa e quais variáveis de ambiente precisa; sem elas,
`configurado()` é falso e o pipeline só avisa.

Política: só APIs oficiais ou fornecedores de dados autorizados. NÃO há
scraping de Shopee, Mercado Livre, TikTok ou Instagram aqui — viola os
termos e quebra fácil.

AVISO DE ESCOPO: os endpoints seguem a documentação pública conhecida, mas
não foram conferidos contra uma conta real nesta entrega. Antes de usar em
produção, conferir campos e permissões na documentação do dia.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import date

from fontes.marketplaces.base import Resposta, Transporte, transporte_urllib

MODULOS = {
    "concorrencia": "Anúncios e concorrentes (Shopee, Mercado Livre)",
    "anuncios_pagos": "Anúncios pagos de concorrentes (Meta Ad Library, TikTok Creative Center)",
    "tendencias": "Tendências (TikTok, Instagram)",
}


class FonteIndisponivel(RuntimeError):
    pass


@dataclass
class Conector:
    id: str
    nome: str
    modulo: str
    fonte: str
    variaveis: tuple[str, ...]
    como_obter: str
    transporte: Transporte = field(default=transporte_urllib, repr=False)

    def configurado(self) -> bool:
        return all(os.environ.get(v) for v in self.variaveis)

    def status(self) -> dict:
        return {
            "id": self.id,
            "nome": self.nome,
            "modulo": self.modulo,
            "fonte": self.fonte,
            "configurado": self.configurado(),
            "variaveis": list(self.variaveis),
            "como_obter": self.como_obter,
        }

    def buscar(self, termo: str) -> list[dict]:
        raise NotImplementedError

    def _evidencia(self, **dados) -> dict:
        return {"fonte": self.fonte, "conector": self.id, "data_coleta": date.today().isoformat(), **dados}

    def _get(self, url: str, params: dict, cabecalhos: dict | None = None) -> object:
        resposta: Resposta = self.transporte("GET", url, params, cabecalhos or {}, None)
        if resposta.status != 200:
            raise FonteIndisponivel(f"{self.nome} respondeu {resposta.status}.")
        return resposta.corpo


@dataclass
class MercadoLivreBusca(Conector):
    """API oficial do Mercado Livre (busca de anúncios no site MLB, com token de app)."""

    def buscar(self, termo: str) -> list[dict]:
        corpo = self._get(
            "https://api.mercadolibre.com/sites/MLB/search",
            {"q": termo, "limit": 20},
            {"Authorization": f"Bearer {os.environ['ALFRED_ML_ACCESS_TOKEN']}"},
        )
        itens = (corpo or {}).get("results") or []
        return [
            self._evidencia(
                titulo=i.get("title"),
                preco=i.get("price"),
                vendas_estimadas=i.get("sold_quantity"),
                avaliacao=None,
                url=i.get("permalink"),
            )
            for i in itens
            if i.get("price") is not None
        ]


@dataclass
class MetaAdLibrary(Conector):
    """Graph API oficial `ads_archive` (Biblioteca de Anúncios da Meta).
    Atenção: fora da União Europeia a API costuma devolver só anúncios de
    temas sociais/política; anúncios comerciais no Brasil podem vir vazios."""

    def buscar(self, termo: str) -> list[dict]:
        corpo = self._get(
            "https://graph.facebook.com/v21.0/ads_archive",
            {
                "search_terms": termo,
                "ad_reached_countries": '["BR"]',
                "ad_active_status": "ACTIVE",
                "fields": "page_name,ad_creative_bodies,ad_delivery_start_time,ad_snapshot_url",
                "limit": 25,
                "access_token": os.environ["ALFRED_META_AD_LIBRARY_TOKEN"],
            },
        )
        return [
            self._evidencia(
                titulo=a.get("page_name"),
                texto=(a.get("ad_creative_bodies") or [None])[0],
                inicio=a.get("ad_delivery_start_time"),
                url=a.get("ad_snapshot_url"),
            )
            for a in (corpo or {}).get("data") or []
        ]


@dataclass
class ProvedorAutorizado(Conector):
    """Fornecedor de dados contratado (com licença para estes dados), num
    contrato simples: GET {URL}?q=termo com `Authorization: Bearer {CHAVE}`,
    devolvendo {"itens": [{"titulo", "preco", "vendas_estimadas",
    "avaliacao", "pontuacao_tendencia", "url"}]}. Um adaptador fino do lado
    do fornecedor traduz o formato dele para este."""

    def buscar(self, termo: str) -> list[dict]:
        url_var, chave_var = self.variaveis
        corpo = self._get(os.environ[url_var], {"q": termo}, {"Authorization": f"Bearer {os.environ[chave_var]}"})
        campos = ("titulo", "preco", "vendas_estimadas", "avaliacao", "pontuacao_tendencia", "url")
        return [self._evidencia(**{c: i.get(c) for c in campos}) for i in (corpo or {}).get("itens") or []]


def _provedor(id_: str, nome: str, modulo: str, fonte: str) -> ProvedorAutorizado:
    prefixo = f"ALFRED_FONTE_{id_.upper()}"
    return ProvedorAutorizado(
        id=id_,
        nome=nome,
        modulo=modulo,
        fonte=fonte,
        variaveis=(f"{prefixo}_URL", f"{prefixo}_CHAVE"),
        como_obter="contrate um fornecedor de dados autorizado e informe a URL e a chave do adaptador",
    )


def conectores_padrao() -> list[Conector]:
    return [
        MercadoLivreBusca(
            id="mercado_livre",
            nome="Mercado Livre (API oficial)",
            modulo="concorrencia",
            fonte="API oficial do Mercado Livre",
            variaveis=("ALFRED_ML_ACCESS_TOKEN",),
            como_obter="crie um app em developers.mercadolivre.com.br e gere o access token",
        ),
        _provedor(
            "shopee", "Shopee (fornecedor autorizado)", "concorrencia", "fornecedor de dados autorizado (Shopee)"
        ),
        MetaAdLibrary(
            id="meta_ad_library",
            nome="Meta Ad Library (API oficial)",
            modulo="anuncios_pagos",
            fonte="Biblioteca de Anúncios da Meta (API oficial)",
            variaveis=("ALFRED_META_AD_LIBRARY_TOKEN",),
            como_obter="confirme a identidade em facebook.com/ID e gere um token de acesso à Ad Library API",
        ),
        _provedor(
            "tiktok_creative_center",
            "TikTok Creative Center (fornecedor autorizado)",
            "anuncios_pagos",
            "TikTok Creative Center via fornecedor autorizado",
        ),
        _provedor("tiktok_tendencias", "Tendências TikTok", "tendencias", "fornecedor de dados autorizado (TikTok)"),
        _provedor(
            "instagram_tendencias", "Tendências Instagram", "tendencias", "fornecedor de dados autorizado (Instagram)"
        ),
    ]
