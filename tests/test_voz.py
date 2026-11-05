"""Voz local (src/voz/): limpeza do texto falado, opções salvas, serviço de
escuta/fala e rotas da API. Microfone, alto-falante e modelos são falsos —
estes testes rodam sem áudio e sem as bibliotecas de voz instaladas. O teste
com os modelos de verdade fica em tests/test_voz_modelos.py."""
from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import numpy as np
import pytest
from fastapi.testclient import TestClient

import index  # noqa: E402
from voz import config as config_voz  # noqa: E402
from voz import servico as servico_mod  # noqa: E402
from voz.motores import DetectorWhisper, contem_alfred, remover_chamada  # noqa: E402
from voz.servico import BLOCO_AMOSTRAS, ServicoVoz  # noqa: E402
from voz.texto_falado import limpar_para_fala  # noqa: E402


@pytest.fixture(autouse=True)
def _config_temporaria(tmp_path, monkeypatch):
    monkeypatch.setenv("ALFRED_VOZ_CONFIG", str(tmp_path / "voz.json"))


# --- texto que vai para a fala -----------------------------------------------


def test_fala_pula_tabelas_codigo_e_formatacao():
    resposta = """## Prioridades

**3 SKUs** precisam de reposição. Veja [o plano](https://x.com/plano).

| SKU | Comprar |
|-----|---------|
| A1  | 50      |

```
codigo
```
- Comprar R$ 1.200,00 do fornecedor Alfa (cobertura de 12%)."""
    falado = limpar_para_fala(resposta)
    assert falado == (
        "Prioridades 3 SKUs precisam de reposição. Veja o plano. "
        "Comprar 1.200,00 reais do fornecedor Alfa (cobertura de 12 por cento)."
    )


def test_fala_longa_e_cortada_no_fim_de_uma_frase_e_avisa_que_o_resto_esta_no_chat():
    falado = limpar_para_fala("Primeira frase importante. " * 60, limite=200)
    assert len(falado) < 260
    assert falado.endswith("O restante está no chat.")
    assert "Primeira frase importante. O restante" in falado


def test_resposta_so_com_tabela_nao_gera_fala():
    assert limpar_para_fala("| a | b |\n|---|---|\n| 1 | 2 |") == ""


# --- palavra de ativação ---------------------------------------------------------


@pytest.mark.parametrize(
    "texto", ["Alfred", "alfred, o que comprar?", "Ô Alfredo!", "aufred me ajuda", "Eu fredo que eu preciso", "O fredo que..."]
)
def test_reconhece_alfred_como_o_whisper_escreve(texto):
    assert contem_alfred(texto)


@pytest.mark.parametrize("texto", ["Alfa Eletrônicos", "fred", "alfredinho"])
def test_nao_dispara_com_palavras_parecidas(texto):
    assert not contem_alfred(texto)


def test_remove_a_chamada_do_inicio_da_pergunta():
    assert remover_chamada("Alfred, o que eu preciso comprar?") == "O que eu preciso comprar?"
    assert remover_chamada("alfredo qual o estoque do SKU 10") == "Qual o estoque do SKU 10"
    assert remover_chamada("Alfred.") == ""
    assert remover_chamada("Eu fredo que eu preciso comprar?") == "Que eu preciso comprar?"
    assert remover_chamada("O fredio que eu preciso comprar esta semana.") == "Que eu preciso comprar esta semana."
    assert remover_chamada("Aufredi, qual o estoque?") == "Qual o estoque?"
    # Sem chamada no começo, a frase fica como está (só a 1ª letra maiúscula).
    assert remover_chamada("qual fornecedor entrega mais rápido?") == "Qual fornecedor entrega mais rápido?"
    # "Fred" no meio da pergunta não é a chamada.
    assert remover_chamada("Quanto o fornecedor do Fred cobra pelo frete?") == "Quanto o fornecedor do Fred cobra pelo frete?"


class _TranscritorFalso:
    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.chamadas = 0

    def transcrever(self, audio):
        self.chamadas += 1
        return self.respostas.pop(0) if self.respostas else ""


def _bloco(volume: float) -> np.ndarray:
    return (np.ones(BLOCO_AMOSTRAS, dtype=np.float32) * volume)


def test_detector_whisper_nao_gasta_processador_em_silencio():
    transcritor = _TranscritorFalso(["Alfred"])
    detector = DetectorWhisper(transcritor)
    for _ in range(60):
        assert detector.processar(_bloco(0.0)) is False
    assert transcritor.chamadas == 0


def test_detector_whisper_dispara_quando_ouve_alfred_e_guarda_o_trecho():
    transcritor = _TranscritorFalso(["bom dia", "Alfred, o que comprar"])
    detector = DetectorWhisper(transcritor)
    disparos = [detector.processar(_bloco(0.1)) for _ in range(40)]
    assert any(disparos)
    assert len(detector.ultima_janela) > 0


# --- opções salvas -------------------------------------------------------------------


def test_opcoes_comecam_desligadas_e_ficam_salvas():
    assert config_voz.carregar() == config_voz.ConfigVoz(entrada=False, resposta=False, voz="pf_dora")
    config_voz.atualizar({"entrada": True, "voz": "pm_alex"})
    assert config_voz.carregar() == config_voz.ConfigVoz(entrada=True, resposta=False, voz="pm_alex")


def test_valores_invalidos_sao_ignorados():
    config_voz.atualizar({"entrada": "sim", "resposta": 1, "voz": "voz_inventada"})
    assert config_voz.carregar() == config_voz.ConfigVoz()


# --- serviço (escuta e fala) com peças falsas ---------------------------------------


class _MicrofoneFalso:
    """Silêncio, depois "Alfred" (fala), a pergunta (fala) e silêncio."""

    def __init__(self, roteiro):
        self.blocos = list(roteiro)
        self.fechado = False

    def ler(self, timeout=0.5):
        if not self.blocos:
            time.sleep(0.01)
            return None
        return self.blocos.pop(0)

    def descartar_pendentes(self):
        pass

    def fechar(self):
        self.fechado = True


class _DetectorFalso:
    def __init__(self, dispara_no_bloco: int):
        self.n = 0
        self.alvo = dispara_no_bloco
        self.ultima_janela = np.zeros(0, dtype=np.float32)

    def reiniciar(self):
        pass

    def processar(self, bloco):
        self.n += 1
        return self.n == self.alvo


class _FalanteFalso:
    def __init__(self):
        self.textos = []

    def sintetizar(self, texto, voz):
        self.textos.append((texto, voz))
        return np.zeros(2400, dtype=np.float32)


class _AltoFalanteFalso:
    def __init__(self):
        self.tocou = threading.Event()
        self.parado = False

    def tocar(self, audio, taxa):
        time.sleep(0.05)
        self.tocou.set()

    def parar(self):
        self.parado = True


def _esperar(condicao, segundos=5.0):
    fim = time.monotonic() + segundos
    while time.monotonic() < fim:
        if condicao():
            return True
        time.sleep(0.02)
    return False


def _eventos(fila):
    saida = []
    while not fila.empty():
        saida.append(fila.get_nowait())
    return saida


def test_ouviu_alfred_grava_ate_o_silencio_e_entrega_a_pergunta_transcrita(monkeypatch):
    monkeypatch.setattr(servico_mod, "SILENCIO_PARA_FIM_S", 0.24)
    roteiro = [_bloco(0.0)] * 5 + [_bloco(0.2)] * 10 + [_bloco(0.0)] * 6
    microfone = _MicrofoneFalso(roteiro)
    transcritor = _TranscritorFalso(["Alfred, quanto devo comprar do SKU 10?"])
    servico = ServicoVoz(
        transcritor=transcritor,
        falante=_FalanteFalso(),
        criar_detector=lambda: _DetectorFalso(dispara_no_bloco=6),
        criar_microfone=lambda: microfone,
        alto_falante=_AltoFalanteFalso(),
    )
    fila = servico.assinar()
    config_voz.atualizar({"entrada": True})
    servico.aplicar_config()
    vistos = []
    assert _esperar(lambda: any(e.get("tipo") == "transcrito" for e in vistos.extend(_eventos(fila)) or vistos))
    servico.parar_escuta()
    transcrito = [e for e in vistos if e["tipo"] == "transcrito"][0]
    assert transcrito["texto"] == "Quanto devo comprar do SKU 10?"
    estados = [e["estado"] for e in vistos if e["tipo"] == "estado"]
    assert estados[:4] == ["parado", "aguardando", "ouvindo", "transcrevendo"]
    assert microfone.fechado


def test_entrada_desligada_nao_abre_o_microfone():
    abriu = []
    servico = ServicoVoz(
        transcritor=_TranscritorFalso([]),
        falante=_FalanteFalso(),
        criar_detector=lambda: _DetectorFalso(1),
        criar_microfone=lambda: abriu.append(1) or _MicrofoneFalso([]),
        alto_falante=_AltoFalanteFalso(),
    )
    config_voz.atualizar({"entrada": False})
    servico.aplicar_config()
    time.sleep(0.2)
    assert abriu == []


def test_microfone_indisponivel_avisa_e_nao_derruba(monkeypatch):
    def sem_microfone():
        raise OSError("nenhum dispositivo de entrada")

    servico = ServicoVoz(
        transcritor=_TranscritorFalso([]), falante=_FalanteFalso(), criar_detector=lambda: _DetectorFalso(1),
        criar_microfone=sem_microfone, alto_falante=_AltoFalanteFalso(),
    )
    fila = servico.assinar()
    servico.iniciar_escuta()
    vistos = []
    assert _esperar(lambda: any(e.get("tipo") == "erro" for e in vistos.extend(_eventos(fila)) or vistos))
    assert servico.estado == "parado"


def test_fala_usa_texto_limpo_e_a_voz_escolhida_e_pausa_a_escuta():
    config_voz.atualizar({"voz": "pm_santa"})
    falante, alto = _FalanteFalso(), _AltoFalanteFalso()
    servico = ServicoVoz(
        transcritor=_TranscritorFalso([]), falante=falante, criar_detector=lambda: _DetectorFalso(1),
        criar_microfone=lambda: _MicrofoneFalso([]), alto_falante=alto,
    )
    assert servico.falar("## Resumo\n**Compre 10 unidades.**\n| a | b |") is True
    assert _esperar(lambda: servico._falando.is_set() or alto.tocou.is_set())
    assert alto.tocou.wait(3)
    assert falante.textos == [("Resumo Compre 10 unidades.", "pm_santa")]
    assert _esperar(lambda: not servico._falando.is_set())


def test_fala_frase_por_frase_comeca_antes_de_gerar_tudo():
    from voz.texto_falado import dividir_em_frases

    assert dividir_em_frases("Ok. O Power Bank está crítico. Compre 30 unidades! E o fone?") == [
        "Ok. O Power Bank está crítico.",
        "Compre 30 unidades! E o fone?",
    ]

    class FalanteLento(_FalanteFalso):
        def sintetizar(self, texto, voz):
            time.sleep(0.2)
            return super().sintetizar(texto, voz)

    tocadas = []

    class AltoFalante(_AltoFalanteFalso):
        def tocar(self, audio, taxa):
            tocadas.append(len(falante.textos))  # quantas frases já tinham sido geradas
            super().tocar(audio, taxa)

    falante, alto = FalanteLento(), AltoFalante()
    servico = ServicoVoz(
        transcritor=_TranscritorFalso([]), falante=falante, criar_detector=lambda: _DetectorFalso(1),
        criar_microfone=lambda: _MicrofoneFalso([]), alto_falante=alto,
    )
    frases = ["Primeira frase da resposta.", "Segunda frase da resposta.", "Terceira frase da resposta.", "Quarta."]
    servico.falar(" ".join(frases))
    assert _esperar(lambda: len(tocadas) == 3) and _esperar(lambda: not servico._falando.is_set())
    assert tocadas[0] < 3  # começou a tocar antes de gerar todas


def test_parar_interrompe_as_frases_seguintes():
    class AltoFalanteDemorado(_AltoFalanteFalso):
        def tocar(self, audio, taxa):
            time.sleep(0.3)
            self.tocou.set()

    falante, alto = _FalanteFalso(), AltoFalanteDemorado()
    servico = ServicoVoz(
        transcritor=_TranscritorFalso([]), falante=falante, criar_detector=lambda: _DetectorFalso(1),
        criar_microfone=lambda: _MicrofoneFalso([]), alto_falante=alto,
    )
    servico.falar(" ".join(f"Esta é a frase número {i} da resposta." for i in range(10)))
    assert alto.tocou.wait(3)
    servico.parar_fala()
    assert _esperar(lambda: not servico._falando.is_set())
    assert len(falante.textos) < 10


def test_preaquecer_carrega_so_o_que_esta_ligado():
    config_voz.atualizar({"resposta": True, "voz": "pf_dora"})
    falante, transcritor = _FalanteFalso(), _TranscritorFalso([])
    servico = ServicoVoz(
        transcritor=transcritor, falante=falante, criar_detector=lambda: _DetectorFalso(1),
        criar_microfone=lambda: _MicrofoneFalso([]), alto_falante=_AltoFalanteFalso(),
    )
    servico.preaquecer()
    assert falante.textos == [("Pronto.", "pf_dora")] and transcritor.chamadas == 0


def test_texto_sem_nada_para_falar_nao_toca_nada():
    falante = _FalanteFalso()
    servico = ServicoVoz(
        transcritor=_TranscritorFalso([]), falante=falante, criar_detector=lambda: _DetectorFalso(1),
        criar_microfone=lambda: _MicrofoneFalso([]), alto_falante=_AltoFalanteFalso(),
    )
    assert servico.falar("| só | tabela |\n|---|---|") is False
    assert falante.textos == []


# --- rotas da API ---------------------------------------------------------------------


def _cliente():
    return TestClient(index.app, raise_server_exceptions=False)


def test_sem_alfred_voz_a_voz_nao_existe(monkeypatch):
    monkeypatch.delenv("ALFRED_VOZ", raising=False)
    cliente = _cliente()
    assert cliente.get("/api/voz/config").json() == {"disponivel": False}
    assert cliente.put("/api/voz/config", json={"entrada": True}).status_code == 404
    assert cliente.post("/api/voz/falar", json={"texto": "oi"}).status_code == 404


class _ServicoFalso:
    estado = "parado"

    def __init__(self):
        self.falado = []
        self.aplicou = 0

    def aplicar_config(self):
        self.aplicou += 1

    def falar(self, texto):
        self.falado.append(texto)
        return True

    def parar_fala(self):
        self.parou = True


@pytest.fixture
def voz_ligada(monkeypatch):
    monkeypatch.setenv("ALFRED_VOZ", "1")
    falso = _ServicoFalso()
    monkeypatch.setattr(servico_mod, "obter_servico", lambda: falso)
    return falso


def test_liga_e_desliga_as_duas_opcoes_pela_api(voz_ligada):
    cliente = _cliente()
    assert cliente.get("/api/voz/config").json()["entrada"] is False
    resposta = cliente.put("/api/voz/config", json={"entrada": True, "resposta": True, "voz": "pm_alex"})
    assert resposta.json() == {"disponivel": True, "entrada": True, "resposta": True, "voz": "pm_alex"}
    assert voz_ligada.aplicou == 1  # a escuta é ligada/desligada na hora
    assert cliente.get("/api/voz/config").json()["resposta"] is True


def test_falar_so_quando_a_resposta_por_voz_esta_ligada(voz_ligada):
    cliente = _cliente()
    assert cliente.post("/api/voz/falar", json={"texto": "Compre 10."}).json()["falando"] is False
    cliente.put("/api/voz/config", json={"resposta": True})
    assert cliente.post("/api/voz/falar", json={"texto": "Compre 10."}).json()["falando"] is True
    assert voz_ligada.falado == ["Compre 10."]


def test_pedido_vindo_de_fora_do_computador_e_recusado(voz_ligada):
    resposta = _cliente().put(
        "/api/voz/config", json={"entrada": True}, headers={"X-Forwarded-For": "203.0.113.9"}
    )
    assert resposta.status_code == 403
    assert config_voz.carregar().entrada is False
