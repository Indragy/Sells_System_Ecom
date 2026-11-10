"""Liga microfone, palavra de ativação, transcrição e fala.

Fluxo com "entrada por voz" ligada: escuta contínua em blocos de 80 ms →
ouviu "Alfred" → grava até ~1 s de silêncio (máx. 15 s) → transcreve → manda
o texto para a tela (evento "transcrito"), que envia ao chat como se a
pessoa tivesse digitado. Se a chamada e a pergunta vierem juntas ("Alfred,
o que comprar?"), a pergunta já é aproveitada.

Fala ("resposta por voz"): a tela manda o texto da resposta; o serviço
limpa (sem tabelas/markdown), sintetiza e toca. Enquanto fala, a escuta
pausa — o Alfred não se ativa com a própria voz.

Microfone e alto-falante são injetáveis (testes rodam sem áudio real).
"""

from __future__ import annotations

import collections
import queue
import threading
import time
from dataclasses import dataclass, field

import numpy as np

from registro import registrar
from voz import config as config_voz
from voz.motores import TAXA_KOKORO, TAXA_MICROFONE, remover_chamada
from voz.texto_falado import dividir_em_frases, limpar_para_fala

BLOCO_AMOSTRAS = 1280  # 80 ms a 16 kHz (tamanho que o openWakeWord espera)
SILENCIO_PARA_FIM_S = 1.0
GRAVACAO_MAXIMA_S = 15.0
LIMIAR_FALA = 0.006  # mínimo; microfones baixos (pico ~0.05) ficavam abaixo de 0.015
# Fala = volume bem acima do barulho de fundo da sala (ventilador, chiado),
# medido continuamente. Sem isso, num notebook barulhento o Alfred achava que
# a pessoa nunca parava de falar e transcrevia ruído o tempo todo.
FATOR_SOBRE_RUIDO = 1.6  # ruído de fundo é constante; fala baixa chega a ~2x o ruído
BLOCOS_PARA_MEDIR_RUIDO = 75  # ~6 s
MAX_BLOCOS_ATRASADOS = 6  # ~0,5 s: além disso, pula o áudio velho e volta ao tempo real


def _volume(bloco: np.ndarray) -> float:
    return float(np.sqrt(np.mean(bloco**2))) if len(bloco) else 0.0


class MicrofoneSounddevice:
    def __init__(self):
        import sounddevice as sd

        self._fila: queue.Queue = queue.Queue(maxsize=200)
        self._fluxo = sd.InputStream(
            samplerate=TAXA_MICROFONE, channels=1, dtype="float32", blocksize=BLOCO_AMOSTRAS, callback=self._chegou
        )
        self._fluxo.start()

    def _chegou(self, dados, _frames, _tempo, _status):
        try:
            self._fila.put_nowait(dados[:, 0].copy())
        except queue.Full:
            pass  # processador atrasado: descarta o bloco mais novo em vez de travar

    def ler(self, timeout: float = 0.5) -> np.ndarray | None:
        try:
            return self._fila.get(timeout=timeout)
        except queue.Empty:
            return None

    def descartar_pendentes(self) -> None:
        while not self._fila.empty():
            self._fila.get_nowait()

    def pendentes(self) -> list[np.ndarray]:
        """Blocos que já chegaram e ainda não foram lidos (sem esperar)."""
        saida = []
        while True:
            try:
                saida.append(self._fila.get_nowait())
            except queue.Empty:
                return saida

    def fechar(self) -> None:
        self._fluxo.stop()
        self._fluxo.close()


class AltoFalanteSounddevice:
    def tocar(self, audio: np.ndarray, taxa: int) -> None:
        import sounddevice as sd

        sd.play(audio, taxa)
        sd.wait()

    def parar(self) -> None:
        import sounddevice as sd

        sd.stop()


@dataclass
class ServicoVoz:
    transcritor: object
    falante: object
    criar_detector: object  # função () -> detector
    criar_microfone: object = MicrofoneSounddevice
    alto_falante: object = field(default_factory=AltoFalanteSounddevice)

    def __post_init__(self):
        self._assinantes: list[queue.Queue] = []
        self._trava = threading.Lock()
        self._falando = threading.Event()
        self._parar_fala = threading.Event()
        self._parar_escuta = threading.Event()
        self._thread_escuta: threading.Thread | None = None
        self.estado = "parado"
        self._volumes = collections.deque(maxlen=BLOCOS_PARA_MEDIR_RUIDO)

    # --- barulho de fundo --------------------------------------------------------
    def _registrar_volume(self, bloco: np.ndarray) -> None:
        self._volumes.append(_volume(bloco))

    def limiar_fala(self) -> float:
        """Volume a partir do qual conta como fala: o maior entre o mínimo fixo e
        1,6x o barulho de fundo (os 20% de trechos mais baixos dos últimos ~6 s)."""
        if len(self._volumes) < 10:
            return LIMIAR_FALA
        ruido = float(np.percentile(np.fromiter(self._volumes, dtype=np.float32), 20))
        return max(LIMIAR_FALA, ruido * FATOR_SOBRE_RUIDO)

    # --- eventos para a tela (Server-Sent Events) ---------------------------
    def assinar(self) -> queue.Queue:
        fila: queue.Queue = queue.Queue(maxsize=50)
        with self._trava:
            self._assinantes.append(fila)
        fila.put({"tipo": "estado", "estado": self.estado})
        return fila

    def cancelar_assinatura(self, fila: queue.Queue) -> None:
        with self._trava:
            if fila in self._assinantes:
                self._assinantes.remove(fila)

    def _emitir(self, evento: dict) -> None:
        with self._trava:
            for fila in list(self._assinantes):
                try:
                    fila.put_nowait(evento)
                except queue.Full:
                    pass

    def _mudar_estado(self, estado: str) -> None:
        self.estado = estado
        self._emitir({"tipo": "estado", "estado": estado})

    # --- escuta ----------------------------------------------------------------
    def aplicar_config(self) -> None:
        """Liga ou desliga a escuta conforme a opção "entrada por voz"."""
        if config_voz.carregar().entrada:
            self.iniciar_escuta()
        else:
            self.parar_escuta()

    def iniciar_escuta(self) -> None:
        if self._thread_escuta and self._thread_escuta.is_alive():
            return
        self._parar_escuta.clear()
        self._thread_escuta = threading.Thread(target=self._laco_escuta, name="alfred-voz-escuta", daemon=True)
        self._thread_escuta.start()

    def parar_escuta(self) -> None:
        self._parar_escuta.set()
        if self._thread_escuta:
            self._thread_escuta.join(timeout=3)
        self._thread_escuta = None
        if not self._falando.is_set():
            self._mudar_estado("parado")

    def _laco_escuta(self) -> None:
        try:
            microfone = self.criar_microfone()
            detector = self.criar_detector()
        except Exception as exc:  # noqa: BLE001 — falha aqui é registrada e nunca derruba o fluxo principal
            registrar("erro", "voz_microfone_indisponivel", excecao=exc)
            self._emitir({"tipo": "erro", "mensagem": "Não consegui abrir o microfone deste computador."})
            self._mudar_estado("parado")
            return
        self._mudar_estado("aguardando")
        try:
            while not self._parar_escuta.is_set():
                bloco = microfone.ler()
                if bloco is None:
                    continue
                blocos = [bloco] + (microfone.pendentes() if hasattr(microfone, "pendentes") else [])
                for b in blocos:
                    self._registrar_volume(b)
                if self._falando.is_set():
                    detector.reiniciar()
                    continue
                if hasattr(detector, "limiar_energia"):
                    detector.limiar_energia = self.limiar_fala()
                # Processador atrasado: o áudio velho só entra no histórico do
                # detector; "Alfred" é procurado no trecho mais recente.
                if len(blocos) > MAX_BLOCOS_ATRASADOS and hasattr(detector, "alimentar"):
                    for b in blocos[:-1]:
                        detector.alimentar(b)
                    ouviu = detector.processar(blocos[-1])
                else:
                    ouviu = False
                    for b in blocos:
                        if detector.processar(b):
                            ouviu = True
                            break
                if ouviu:
                    self._atender(microfone, getattr(detector, "ultima_janela", None))
                    detector.reiniciar()
                    microfone.descartar_pendentes()
                    if not self._parar_escuta.is_set():
                        self._mudar_estado("aguardando")
        except Exception as exc:  # noqa: BLE001 — falha aqui é registrada e nunca derruba o fluxo principal
            registrar("erro", "voz_escuta_falhou", excecao=exc)
            self._emitir({"tipo": "erro", "mensagem": "A escuta por voz parou por um erro. Desligue e ligue de novo."})
        finally:
            microfone.fechar()

    def _atender(self, microfone, inicio_da_fala=None) -> None:
        self._mudar_estado("ouvindo")
        self._emitir({"tipo": "ativado"})
        audio = self._gravar_ate_silencio(microfone)
        if inicio_da_fala is not None and len(inicio_da_fala):
            audio = np.concatenate([inicio_da_fala.astype(np.float32), audio])
        self._mudar_estado("transcrevendo")
        texto = remover_chamada(self.transcritor.transcrever(audio)) if audio.size else ""
        if texto:
            self._emitir({"tipo": "transcrito", "texto": texto})
        else:
            self._emitir({"tipo": "nada_ouvido"})

    def _gravar_ate_silencio(self, microfone) -> np.ndarray:
        blocos: list[np.ndarray] = []
        silencio = 0.0
        falou = False
        inicio = time.monotonic()
        duracao_bloco = BLOCO_AMOSTRAS / TAXA_MICROFONE
        limiar = self.limiar_fala()
        while time.monotonic() - inicio < GRAVACAO_MAXIMA_S and not self._parar_escuta.is_set():
            bloco = microfone.ler(timeout=1.0)
            if bloco is None:
                break
            blocos.append(bloco)
            if _volume(bloco) >= limiar:
                falou, silencio = True, 0.0
            else:
                silencio += duracao_bloco
            # Espera a pessoa começar a falar (até 4 s) e depois ~1 s de silêncio.
            if (falou and silencio >= SILENCIO_PARA_FIM_S) or (not falou and silencio >= 4.0):
                break
        return np.concatenate(blocos) if blocos else np.zeros(0, dtype=np.float32)

    # --- fala --------------------------------------------------------------------
    def falar(self, texto_markdown: str) -> bool:
        texto = limpar_para_fala(texto_markdown)
        if not texto:
            return False
        voz = config_voz.carregar().voz
        threading.Thread(target=self._falar, args=(texto, voz), name="alfred-voz-fala", daemon=True).start()
        return True

    def _falar(self, texto: str, voz: str) -> None:
        """Gera e toca frase por frase: a 1ª frase começa a tocar em poucos
        segundos e as seguintes são geradas enquanto ela toca. Num processador
        lento, gerar a resposta inteira antes de falar levava mais de 1 minuto."""
        self._falando.set()
        self._parar_fala.clear()
        estado_anterior = self.estado
        self._mudar_estado("falando")
        prontas: queue.Queue = queue.Queue(maxsize=2)
        fim = object()

        def gerar():
            try:
                for frase in dividir_em_frases(texto):
                    if self._parar_fala.is_set():
                        break
                    audio = self.falante.sintetizar(frase, voz)
                    if audio.size:
                        prontas.put(audio)
            except Exception as exc:  # noqa: BLE001 — avisado na tela
                prontas.put(exc)
            finally:
                prontas.put(fim)

        threading.Thread(target=gerar, name="alfred-voz-gera", daemon=True).start()
        try:
            while True:
                item = prontas.get()
                if item is fim:
                    break
                if isinstance(item, Exception):
                    raise item
                if not self._parar_fala.is_set():
                    self.alto_falante.tocar(item, TAXA_KOKORO)
        except Exception as exc:  # noqa: BLE001 — falha aqui é registrada e nunca derruba o fluxo principal
            registrar("erro", "voz_fala_falhou", excecao=exc)
            self._emitir({"tipo": "erro", "mensagem": "Não consegui falar a resposta agora."})
        finally:
            time.sleep(0.3)  # o eco do alto-falante some antes de voltar a ouvir
            self._falando.clear()
            self._mudar_estado("aguardando" if self._thread_escuta and estado_anterior != "parado" else "parado")

    def preaquecer(self) -> None:
        """Carrega (e na 1ª vez baixa) os modelos das opções ligadas, para a 1ª
        pergunta/resposta não esperar por isso. Erros só vão para o registro."""
        config = config_voz.carregar()
        try:
            if config.resposta:
                self.falante.sintetizar("Pronto.", config.voz)
            if config.entrada:
                self.transcritor.transcrever(np.zeros(TAXA_MICROFONE // 2, dtype=np.float32))
        except Exception as exc:  # noqa: BLE001
            registrar("aviso", "voz_preaquecer_falhou", excecao=exc)

    def parar_fala(self) -> None:
        self._parar_fala.set()
        self.alto_falante.parar()


_servico: ServicoVoz | None = None
_trava_servico = threading.Lock()


def obter_servico() -> ServicoVoz:
    """Serviço único do processo, com os motores reais (carregados na 1ª vez)."""
    global _servico
    with _trava_servico:
        if _servico is None:
            from voz.motores import MODELO_ATIVACAO, Falante, Transcritor, criar_detector, modelo_pergunta

            ativacao = Transcritor(MODELO_ATIVACAO)
            pergunta = ativacao if modelo_pergunta() == MODELO_ATIVACAO else Transcritor(modelo_pergunta())
            _servico = ServicoVoz(
                transcritor=pergunta, falante=Falante(), criar_detector=lambda: criar_detector(ativacao)
            )
        return _servico
