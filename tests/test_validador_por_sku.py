"""Auditoria independente de 10/11/2026, P1: a conferência só checava se o
número existia em ALGUM lugar dos dados. Aceitava a quantidade de um SKU
atribuída a outro, número por extenso e ordem contrária ao plano."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from validador_ia import numero_por_extenso, validar_texto  # noqa: E402

PAYLOAD = {
    "total_skus_analisados": 3,
    "horizonte_dias": 30,
    "skus": [
        {"sku": "S020", "produto": "Cabo", "quantidade_sugerida": 151, "custo_estimado_compra": 1510.0,
         "lead_time_dias": 15, "cobertura_dias": 4.0, "urgencia": "Crítico"},
        {"sku": "S021", "produto": "Fone", "quantidade_sugerida": 60, "custo_estimado_compra": 900.0,
         "lead_time_dias": 10, "cobertura_dias": 8.0, "urgencia": "Atenção"},
        {"sku": "S022", "produto": "Capa", "quantidade_sugerida": 0, "custo_estimado_compra": 0.0,
         "lead_time_dias": 12, "cobertura_dias": 40.0, "urgencia": "OK"},
    ],
    "financeiro": {"custo_total_compras_sugeridas": 2410.0},
}


def test_quantidade_de_outro_sku_na_frase_e_recusada():
    assert validar_texto("Compre 60 unidades do S021.", PAYLOAD).ok
    r = validar_texto("Compre 151 unidades do S021.", PAYLOAD)
    assert not r.ok and "151" in r.numeros_invalidos


def test_numeros_gerais_continuam_aceitos_na_frase_do_sku():
    assert validar_texto("O S021 tem lead time de 10 dias; o plano total custa R$ 2.410,00 em 30 dias.", PAYLOAD).ok


def test_numero_por_extenso_e_conferido():
    assert numero_por_extenso("cento e cinquenta e uma") == 151
    assert numero_por_extenso("dois mil e trezentos") == 2300
    assert validar_texto("Compre sessenta unidades do S021.", PAYLOAD).ok
    r = validar_texto("Compre setecentas e vinte unidades do S021.", PAYLOAD)
    assert not r.ok


def test_ordem_contraria_ao_plano_e_recusada():
    r = validar_texto("Não compre nada do S021 agora.", PAYLOAD)
    assert not r.ok and r.contradicoes
    r = validar_texto("Recomendo comprar o S022 já.", PAYLOAD)
    assert not r.ok and r.contradicoes
    assert validar_texto("O S022 não precisa de compra agora.", PAYLOAD).ok
    assert validar_texto("Priorize a compra do S020.", PAYLOAD).ok
