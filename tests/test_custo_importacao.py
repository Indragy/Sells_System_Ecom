"""Calculadora de custo desembarcado de importação (dados fictícios)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import ferramentas_modos  # noqa: E402
import nucleo_financeiro  # noqa: E402
from modos.base import FERRAMENTAS_BASE  # noqa: E402

COMPLETO = dict(
    quantidade=1000,
    preco_unitario_moeda=2,
    cambio=5,
    frete_internacional_moeda=300,
    seguro_moeda=20,
    ii_percentual=20,
    ipi_percentual=10,
    pis_percentual=2.1,
    cofins_percentual=9.65,
    icms_percentual=18,
    taxa_siscomex=154.23,
    afrmm_percentual=8,
    despesas_locais=1500,
)


def test_conta_feita_a_mao():
    r = nucleo_financeiro.custo_importacao(**COMPLETO)
    # VA = (2000 + 300 + 20) × 5 = 11600; II 2320; IPI (11600+2320)×10% = 1392
    assert r["valor_aduaneiro"] == 11600
    assert r["ii"] == 2320
    assert r["ipi"] == 1392
    assert r["afrmm"] == 120  # 300 × 5 × 8%
    # base ICMS = (11600+2320+1392+243.6+1119.4+154.23+120) / 0.82
    assert r["base_icms"] == pytest.approx(20669.79, abs=0.01)
    assert r["icms"] == pytest.approx(3720.56, abs=0.01)
    assert r["custo_total"] == pytest.approx(22169.79, abs=0.01)
    assert r["custo_unitario"] == pytest.approx(22.17, abs=0.01)
    assert r["lacunas"] == []


def test_aliquota_faltando_vira_lacuna_nao_numero_inventado():
    r = nucleo_financeiro.custo_importacao(quantidade=10, preco_unitario_moeda=1, cambio=5)
    assert r["ii"] == 0 and r["icms"] == 0
    assert len(r["lacunas"]) == 6  # 5 alíquotas + Siscomex
    assert any("II" in lacuna for lacuna in r["lacunas"])


def test_creditos_reduzem_custo_mas_nao_desembolso():
    sem = nucleo_financeiro.custo_importacao(**COMPLETO)
    com = nucleo_financeiro.custo_importacao(**COMPLETO, tributos_creditaveis=["icms", "pis", "cofins"])
    assert com["desembolso_total"] == sem["desembolso_total"]
    assert com["custo_total"] == pytest.approx(sem["custo_total"] - 3720.56 - 243.6 - 1119.4, abs=0.02)


@pytest.mark.parametrize(
    "ajuste",
    [{"cambio": 0}, {"quantidade": 0}, {"icms_percentual": 100}, {"tributos_creditaveis": ["ii"]}],
)
def test_entradas_invalidas(ajuste):
    with pytest.raises(ValueError):
        nucleo_financeiro.custo_importacao(**{**COMPLETO, **ajuste})


def test_ferramenta_registrada_no_chat():
    assert "custo_importacao" in FERRAMENTAS_BASE
    assert "custo_importacao" in ferramentas_modos.DEFINICOES
    r = ferramentas_modos.EXECUTORES["custo_importacao"]({**COMPLETO, "campo_estranho": 1}, None, {}, "")
    assert r["custo_unitario"] == pytest.approx(22.17, abs=0.01)
