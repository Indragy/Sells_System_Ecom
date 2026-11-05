"""
Voz local do Alfred (opcional): ouvir com faster-whisper, falar com Kokoro e
ativar pela palavra "Alfred" (openWakeWord com modelo próprio, ou o próprio
whisper enquanto esse modelo não existe), usando microfone e alto-falante do
computador onde o servidor roda (sounddevice).

Só é carregado quando ALFRED_VOZ=1 — a versão publicada na nuvem nunca
importa estas bibliotecas (pesadas) nem acessa áudio. Dependências em
requirements-voz.txt; requer Python 3.10–3.11 (limite do openWakeWord e do
Kokoro); o Kokoro traz o espeak-ng embutido (licença GPL-3.0, usado pelo
Kokoro para a pronúncia em português).
"""
