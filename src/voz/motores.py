"""Os três motores de voz, carregados só quando usados pela primeira vez
(cada um baixa o próprio modelo na 1ª execução e depois funciona offline):

- Transcritor: faster-whisper, português, CPU (int8). A pergunta usa o modelo
  "small" (acerta bem mais em português, ~2–4 s); a procura por "Alfred", que
  roda a cada meio segundo, usa o "base" (rápido). ALFRED_VOZ_MODELO troca o
  da pergunta (ex.: "base" em computador fraco, "medium" para mais acerto).
- Falante: Kokoro (versão ONNX, sem PyTorch), voz pt-br, 24 kHz.
- Detectores da palavra "Alfred":
    * DetectorOpenWakeWord: modelo próprio treinado para "Alfred" (arquivo
      .onnx/.tflite em ALFRED_VOZ_MODELO_ATIVACAO). Os modelos prontos do
      openWakeWord têm licença NÃO comercial e não são usados aqui.
    * DetectorWhisper: enquanto o modelo próprio não existe, procura
      "Alfred" transcrevendo trechos curtos com o mesmo whisper — funciona
      em português sem treino, ao custo de mais processamento.
"""

from __future__ import annotations

import difflib
import os
import re
import threading
import unicodedata

import numpy as np

TAXA_MICROFONE = 16_000  # whisper e openWakeWord trabalham em 16 kHz
TAXA_KOKORO = 24_000
MODELO_ATIVACAO = "base"


def modelo_pergunta() -> str:
    return os.environ.get("ALFRED_VOZ_MODELO", "small").strip() or "small"


def _normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in texto if not unicodedata.combining(c))


# Como o whisper (modelo base) escreve "Alfred" falado em português —
# incluindo os cortes que acontecem quando a chamada vem colada na pergunta
# ("Alfred, o que..." -> "Eu fredo que..." / "O fredo que..."). "fred"
# sozinho NÃO conta (nome comum demais para disparar sem querer).
_VARIANTES = r"(?:alfred|alfredo|alfredi|alfrede|alfret|aufred|aufredo|aufret|fredo|fredi)"
_PADRAO_ALFRED = re.compile(r"\b" + _VARIANTES + r"\b")


def contem_alfred(texto: str) -> bool:
    return bool(_PADRAO_ALFRED.search(_normalizar(texto)))


def _parece_alfred(palavra: str) -> bool:
    limpa = re.sub(r"\W", "", _normalizar(palavra))
    return "fred" in limpa or difflib.SequenceMatcher(None, limpa, "alfred").ratio() >= 0.7


def remover_chamada(texto: str) -> str:
    """'Alfred, o que comprar?' -> 'O que comprar?'. A chamada não faz parte
    da pergunta. Como o whisper escreve "Alfred" de muitos jeitos quando ele
    vem colado na frase ("O fredio que...", "Eu fredo..."), a comparação é
    aproximada e só olha as 3 primeiras palavras."""
    palavras = texto.strip().split()
    for posicao, palavra in enumerate(palavras[:3]):
        if _parece_alfred(palavra):
            resto = " ".join(palavras[posicao + 1 :]).lstrip(" ,.!?:;-")
            return resto[:1].upper() + resto[1:] if resto else ""
    return texto.strip()[:1].upper() + texto.strip()[1:]


DICA_ALFRED = "Alfred,"
GANHO_MAXIMO = 40.0  # não transforma silêncio em ruído alto


class Transcritor:
    def __init__(self, modelo: str = "base"):
        self._nome = modelo
        self._modelo = None
        self._trava = threading.Lock()

    def _carregar(self):
        if self._modelo is None:
            from faster_whisper import WhisperModel

            self._modelo = WhisperModel(
                self._nome, device="cpu", compute_type="int8", cpu_threads=max(1, os.cpu_count() or 4)
            )
        return self._modelo

    def transcrever(self, audio: np.ndarray, dica: str | None = DICA_ALFRED) -> str:
        """`audio`: float32 mono 16 kHz.

        Duas ajudas medidas com microfone de notebook (pico ~0.05) e barulho de
        fundo: o volume é normalizado antes (o whisper erra mais com áudio
        baixo) e o modelo é avisado de que "Alfred" pode aparecer. Sem elas,
        "Alfred" virava "ao preço"/"ao prédio" e a ativação acertava 5 de 18
        frases; com elas, 18 de 18, sem alarme falso em ruído puro."""
        audio = audio.astype(np.float32)
        pico = float(np.abs(audio).max()) if audio.size else 0.0
        if pico > 1e-4:
            audio = audio * min(0.6 / pico, GANHO_MAXIMO)
        with self._trava:
            segmentos, _ = self._carregar().transcribe(
                audio, language="pt", vad_filter=True, beam_size=1, initial_prompt=dica
            )
            return " ".join(s.text.strip() for s in segmentos).strip()


_URL_KOKORO = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
ARQUIVOS_KOKORO = {"kokoro-v1.0.onnx": 325_532_387, "voices-v1.0.bin": 28_214_398}


def pasta_modelos() -> str:
    return os.environ.get("ALFRED_VOZ_MODELOS") or os.path.join(os.path.expanduser("~"), ".alfred", "modelos")


def _baixar_kokoro() -> tuple[str, str]:
    """Baixa os 2 arquivos do Kokoro (~350 MB) na 1ª vez; depois usa offline."""
    import urllib.request

    pasta = pasta_modelos()
    os.makedirs(pasta, exist_ok=True)
    caminhos = []
    for nome, tamanho in ARQUIVOS_KOKORO.items():
        destino = os.path.join(pasta, nome)
        if not (os.path.exists(destino) and os.path.getsize(destino) == tamanho):
            parcial = destino + ".baixando"
            marcos = set()

            def progresso(blocos, tamanho_bloco, total, nome=nome, marcos=marcos):
                pct = min(100, blocos * tamanho_bloco * 100 // max(total, 1))
                if pct // 10 not in marcos:  # aparece na janela preta: 0%, 10%... 100%
                    marcos.add(pct // 10)
                    print(f"  Baixando a voz do Alfred ({nome}): {pct}%", flush=True)

            urllib.request.urlretrieve(_URL_KOKORO + nome, parcial, progresso)  # noqa: S310 — URL vem da configuração do servidor (https), nunca do usuário
            if os.path.getsize(parcial) != tamanho:
                os.remove(parcial)
                raise OSError(f"download incompleto do modelo de voz ({nome})")
            os.replace(parcial, destino)
        caminhos.append(destino)
    return caminhos[0], caminhos[1]


class Falante:
    """Kokoro em ONNX (kokoro-onnx): mesmas vozes do Kokoro original, sem o
    PyTorch — que não roda em processadores sem AVX (ex.: Core 2 Quad, onde
    fechava o programa com "instrução ilegal") e ocupa ~2 GB."""

    def __init__(self):
        self._kokoro = None
        self._trava = threading.Lock()

    def sintetizar(self, texto: str, voz: str) -> np.ndarray:
        """Áudio float32 mono 24 kHz."""
        with self._trava:
            if self._kokoro is None:
                from kokoro_onnx import Kokoro

                self._kokoro = Kokoro(*_baixar_kokoro())
            audio, taxa = self._kokoro.create(texto, voice=voz, speed=1.0, lang="pt-br")
            audio = np.asarray(audio, dtype=np.float32)
            if taxa != TAXA_KOKORO and audio.size:
                tempos = np.arange(int(len(audio) * TAXA_KOKORO / taxa)) / TAXA_KOKORO
                audio = np.interp(tempos, np.arange(len(audio)) / taxa, audio).astype(np.float32)
            return audio


class DetectorWhisper:
    """Procura "Alfred" nos últimos ~2 s de áudio, só quando há som acima do
    barulho de fundo (economiza processador em silêncio e com ventilador)."""

    JANELA_S = 2.0
    PASSO_S = 0.5
    LIMIAR_ENERGIA = 0.004  # microfone de notebook com fala normal chega a ~0.006

    def __init__(self, transcritor: Transcritor):
        self._transcritor = transcritor
        self._buffer = np.zeros(0, dtype=np.float32)
        self._desde_ultima = 0
        # Ajustado pelo serviço conforme o barulho de fundo medido na sala.
        self.limiar_energia = self.LIMIAR_ENERGIA
        # Áudio em que "Alfred" foi ouvido: pode já trazer o começo da pergunta.
        self.ultima_janela = np.zeros(0, dtype=np.float32)

    def reiniciar(self) -> None:
        self._buffer = np.zeros(0, dtype=np.float32)
        self._desde_ultima = 0

    def alimentar(self, bloco: np.ndarray) -> None:
        """Guarda o áudio sem procurar "Alfred" (usado para alcançar o tempo
        real quando o processador ficou para trás)."""
        janela = int(self.JANELA_S * TAXA_MICROFONE)
        self._buffer = np.concatenate([self._buffer, bloco])[-janela:]
        self._desde_ultima += len(bloco)

    def processar(self, bloco: np.ndarray) -> bool:
        janela = int(self.JANELA_S * TAXA_MICROFONE)
        self.alimentar(bloco)
        if self._desde_ultima < self.PASSO_S * TAXA_MICROFONE or len(self._buffer) < janela // 2:
            return False
        self._desde_ultima = 0
        # Volume do trecho de 80 ms mais alto da janela (não a média dos 2 s:
        # um "Alfred" curto cercado de silêncio ficaria abaixo do limite).
        trechos = self._buffer[: len(self._buffer) // 1280 * 1280].reshape(-1, 1280)
        if trechos.size == 0 or float(np.sqrt((trechos**2).mean(axis=1)).max()) < self.limiar_energia:
            return False
        if contem_alfred(self._transcritor.transcrever(self._buffer)):
            self.ultima_janela = self._buffer.copy()
            self.reiniciar()
            return True
        return False


class DetectorOpenWakeWord:
    """Modelo próprio de "Alfred" treinado com o openWakeWord."""

    LIMIAR = 0.5

    def __init__(self, caminho_modelo: str):
        from openwakeword.model import Model

        framework = "onnx" if caminho_modelo.endswith(".onnx") else "tflite"
        self._modelo = Model(wakeword_models=[caminho_modelo], inference_framework=framework)

    def reiniciar(self) -> None:
        self._modelo.reset()

    def processar(self, bloco: np.ndarray) -> bool:
        pcm16 = np.clip(bloco * 32767, -32768, 32767).astype(np.int16)
        pontuacoes = self._modelo.predict(pcm16)
        return any(valor >= self.LIMIAR for valor in pontuacoes.values())


def criar_detector(transcritor: Transcritor):
    caminho = os.environ.get("ALFRED_VOZ_MODELO_ATIVACAO")
    if caminho:
        return DetectorOpenWakeWord(caminho)
    return DetectorWhisper(transcritor)
