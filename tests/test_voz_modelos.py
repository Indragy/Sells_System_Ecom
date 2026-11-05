"""Voz com os modelos DE VERDADE (faster-whisper base/small + Kokoro pt-br).

Pulado automaticamente quando as bibliotecas de voz não estão instaladas
(requirements-voz.txt, Python 3.10–3.11). As falas são geradas pelo Kokoro e
entram no serviço como se viessem do microfone — o caminho todo é o real,
só o microfone e o alto-falante físicos são trocados.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import numpy as np
import pytest

pytest.importorskip("faster_whisper")
pytest.importorskip("kokoro")

from voz import config as config_voz  # noqa: E402
from voz.motores import TAXA_KOKORO, TAXA_MICROFONE, DetectorWhisper, Falante, Transcritor  # noqa: E402
from voz.servico import BLOCO_AMOSTRAS, ServicoVoz  # noqa: E402


@pytest.fixture(scope="module")
def motores():
    return Transcritor("base"), Falante(), Transcritor("small")


def _para_16k(audio: np.ndarray) -> np.ndarray:
    tempos_origem = np.arange(len(audio)) / TAXA_KOKORO
    tempos_destino = np.arange(int(len(audio) * TAXA_MICROFONE / TAXA_KOKORO)) / TAXA_MICROFONE
    return np.interp(tempos_destino, tempos_origem, audio).astype(np.float32)


def _em_blocos(audio: np.ndarray) -> list[np.ndarray]:
    return [audio[i : i + BLOCO_AMOSTRAS] for i in range(0, len(audio) - BLOCO_AMOSTRAS + 1, BLOCO_AMOSTRAS)]


def test_kokoro_fala_em_portugues_e_o_whisper_entende(motores):
    transcritor, falante, _ = motores
    audio = falante.sintetizar("Quantas unidades do fone de ouvido eu devo comprar?", "pf_dora")
    assert len(audio) / TAXA_KOKORO > 1.0
    texto = transcritor.transcrever(_para_16k(audio)).lower()
    assert "fone" in texto and "comprar" in texto


def test_detector_dispara_com_alfred_e_nao_com_outra_frase(motores):
    transcritor, falante, _ = motores
    silencio = np.zeros(TAXA_MICROFONE, dtype=np.float32)

    def roda(frase: str) -> bool:
        detector = DetectorWhisper(transcritor)
        audio = np.concatenate([silencio, _para_16k(falante.sintetizar(frase, "pm_alex")), silencio])
        return any(detector.processar(b) for b in _em_blocos(audio))

    assert roda("Alfred.") is True
    assert roda("Bom dia, tudo bem com você?") is False


@pytest.mark.parametrize("pico", [None, 0.05], ids=["volume_normal", "microfone_baixo"])
def test_ponta_a_ponta_alfred_e_a_pergunta_viram_texto_no_chat(motores, tmp_path, monkeypatch, pico):
    monkeypatch.setenv("ALFRED_VOZ_CONFIG", str(tmp_path / "voz.json"))
    transcritor, falante, pergunta = motores  # como em produção: base acha "Alfred", small transcreve
    silencio = np.zeros(TAXA_MICROFONE, dtype=np.float32)
    fala = _para_16k(falante.sintetizar("Alfred, o que eu preciso comprar esta semana?", "pf_dora"))
    if pico:  # mesmo volume medido num notebook real (pico 0.053 falando normalmente)
        fala = fala / np.abs(fala).max() * pico
        fala = fala + np.random.default_rng(0).normal(0, 0.001, len(fala)).astype(np.float32)
        silencio = np.random.default_rng(1).normal(0, 0.001, TAXA_MICROFONE).astype(np.float32)
    blocos = _em_blocos(np.concatenate([silencio, fala, silencio, silencio]))

    class Microfone:
        def ler(self, timeout=0.5):
            if blocos:
                return blocos.pop(0)
            time.sleep(0.02)
            return None

        def descartar_pendentes(self):
            pass

        def fechar(self):
            pass

    class AltoFalante:
        def tocar(self, audio, taxa):
            pass

        def parar(self):
            pass

    servico = ServicoVoz(
        transcritor=pergunta,
        falante=falante,
        criar_detector=lambda: DetectorWhisper(transcritor),
        criar_microfone=Microfone,
        alto_falante=AltoFalante(),
    )
    fila = servico.assinar()
    config_voz.atualizar({"entrada": True})
    servico.aplicar_config()
    transcrito = None
    fim = time.monotonic() + 60
    while time.monotonic() < fim and transcrito is None:
        try:
            evento = fila.get(timeout=1)
        except Exception:
            continue
        if evento.get("tipo") == "transcrito":
            transcrito = evento["texto"]
    servico.parar_escuta()
    assert transcrito is not None
    assert "preciso comprar esta semana" in transcrito.lower(), transcrito
    assert not transcrito.lower().startswith("alfred")  # a chamada não entra na pergunta
