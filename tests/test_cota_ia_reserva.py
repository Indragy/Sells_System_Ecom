"""Etapa 3 do plano comercial: a cota de IA é reservada ANTES da chamada.
Antes, o chat só conferia "já passou do teto?" e somava o gasto no fim — N
mensagens simultâneas passavam todas."""
from __future__ import annotations

import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import cota_ia  # noqa: E402


def _limpo(monkeypatch, teto="1.00", teto_global="0"):
    monkeypatch.setenv("ALFRED_TETO_CUSTO_IA_DIA_USD", teto)
    monkeypatch.setenv("ALFRED_TETO_CUSTO_IA_GLOBAL_DIA_USD", teto_global)
    monkeypatch.delenv("ALFRED_TETO_IA_POR_PRICE", raising=False)
    monkeypatch.delenv("UPSTASH_REDIS_REST_URL", raising=False)
    cota_ia.limpar()


def test_reservas_simultaneas_nunca_passam_do_teto(monkeypatch):
    _limpo(monkeypatch)
    aprovadas = []
    barreira = threading.Barrier(50)

    def tentar():
        barreira.wait()
        if cota_ia.reservar("empresa-1", 0.10):
            aprovadas.append(1)

    threads = [threading.Thread(target=tentar) for _ in range(50)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(aprovadas) == 10  # 10 x 0,10 = teto de 1,00
    assert cota_ia.gasto_hoje("empresa-1") <= 1.00 + 1e-9


def test_ajuste_devolve_a_sobra_e_cobra_a_diferenca(monkeypatch):
    _limpo(monkeypatch)
    assert cota_ia.reservar("empresa-1", 0.30)
    cota_ia.ajustar("empresa-1", 0.30, 0.05)  # custou menos: devolve
    assert abs(cota_ia.gasto_hoje("empresa-1") - 0.05) < 1e-9
    assert cota_ia.reservar("empresa-1", 0.30)
    cota_ia.ajustar("empresa-1", 0.30, None)  # IA não rodou: devolve tudo
    assert abs(cota_ia.gasto_hoje("empresa-1") - 0.05) < 1e-9


def test_teto_global_segura_todas_as_empresas_somadas(monkeypatch):
    _limpo(monkeypatch, teto="1.00", teto_global="0.25")
    assert cota_ia.reservar("empresa-1", 0.10)
    assert cota_ia.reservar("empresa-2", 0.10)
    assert not cota_ia.reservar("empresa-3", 0.10)  # global estouraria
    assert cota_ia.gasto_hoje("empresa-3") == 0  # negada não fica cobrada
    assert cota_ia.excedeu("empresa-3") is False
    cota_ia.registrar_gasto("empresa-1", 0.10)
    assert cota_ia.excedeu("empresa-3")  # global atingido vale para todas


def test_reserva_padrao_segue_o_preco_do_modelo(monkeypatch):
    monkeypatch.delenv("ALFRED_RESERVA_IA_USD", raising=False)
    monkeypatch.setenv("ALFRED_MODELO_IA", "claude-sonnet-5")
    # 25 mil tokens x US$ 2/M + 2 x 1500 x US$ 10/M = 0,05 + 0,03
    assert cota_ia.estimativa_reserva_usd() == 0.08
