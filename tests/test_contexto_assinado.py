"""Auditoria independente de 10/11/2026: a análise guardada no navegador
voltava sem conferência — números alterados seriam usados como do Alfred."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from contexto_assinado import assinar, conferir  # noqa: E402

PAYLOAD = {"skus": [{"sku": "A", "quantidade_sugerida": 90, "custo_estimado_compra": 900.0, "cobertura_dias": 12.5}],
           "data_referencia": "2026-10-31", "_analise_id": "abc"}


def test_ida_e_volta_pelo_navegador_confere():
    assinado = assinar(PAYLOAD, "empresa-1")
    volta = json.loads(json.dumps(assinado).replace("900.0", "900"))  # o JavaScript escreve 900.0 como 900
    assert conferir(volta, "empresa-1") is not None


def test_numero_alterado_no_navegador_e_recusado():
    assinado = assinar(PAYLOAD, "empresa-1")
    adulterado = json.loads(json.dumps(assinado))
    adulterado["skus"][0]["quantidade_sugerida"] = 10000
    assert conferir(adulterado, "empresa-1") is None


def test_analise_de_outra_empresa_e_recusada():
    assert conferir(assinar(PAYLOAD, "empresa-1"), "empresa-2") is None


def test_sem_assinatura_e_recusada():
    assert conferir(dict(PAYLOAD), "empresa-1") is None
