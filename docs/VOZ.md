# Voz local do Alfred

O Alfred pode ouvir e falar **no seu computador**: você diz "Alfred", faz a
pergunta, e ele responde no chat (sempre em texto) e, se quiser, em voz alta.
O áudio é processado na sua máquina — para a internet vai só o texto da
pergunta, como acontece quando você digita.

## Instalar (uma vez)

1. **Python 3.11** (3.10 também serve; 3.12+ ainda não é suportado pelo
   openWakeWord).
2. Nada mais para instalar à parte: o Kokoro já traz o espeak-ng (pronúncia
   em português) embutido. No Linux, instale só `libportaudio2` (microfone).
   **No Windows, o jeito mais fácil:** dois cliques em `instalar-voz-windows.bat`
   e depois em `iniciar-alfred-windows.bat` (pede a chave da Anthropic uma vez
   e abre o navegador sozinho).
3. Ou, pelo terminal, na pasta do Alfred:
   ```
   python3.11 -m venv .venv-voz
   .venv-voz/bin/pip install -r requirements.txt -r requirements-voz.txt
   ```
   (No Windows: `.venv-voz\Scripts\pip ...`.) O Kokoro roda em ONNX, sem
   PyTorch (funciona até em processador antigo, sem AVX). Na primeira vez que a
   voz for usada, os modelos (~850 MB: whisper base e small + Kokoro)
   são baixados e depois tudo funciona sem internet.

## Qual modelo entende a fala

A pergunta é transcrita com o whisper **small** (bom em português, ~2–4 s
num notebook comum); só a procura por "Alfred" usa o **base**, mais leve.
Em computador fraco, `ALFRED_VOZ_MODELO=base` deixa mais rápido (erra mais);
para acertar ainda mais, `ALFRED_VOZ_MODELO=medium` (mais lento).

## Usar

```
cd api
ALFRED_MODO_LOCAL=1 ALFRED_VOZ=1 ../.venv-voz/bin/python -m uvicorn index:app --host 127.0.0.1 --port 8000
```
(No Windows PowerShell: `$env:ALFRED_MODO_LOCAL="1"; $env:ALFRED_VOZ="1"; ..\.venv-voz\Scripts\python -m uvicorn index:app --host 127.0.0.1 --port 8000`.)

Abra http://127.0.0.1:8000/app → **Conta** (engrenagem) → **Voz neste
computador**:

- **Entrada por voz**: diga "Alfred" e a pergunta ("Alfred, o que eu preciso
  comprar esta semana?"). O topo mostra *Diga "Alfred"* → *Ouvindo…* →
  *Entendendo…*. A pergunta aparece no chat e é enviada sozinha.
- **Resposta por voz**: o Alfred lê a resposta (sem tabelas; textos longos
  são resumidos e o resto fica no chat). O botão **Parar** no topo interrompe.
- **Voz**: Dora (feminina), Alex ou Santa (masculinas).

As opções ficam salvas em `~/.alfred/voz.json`. As rotas de voz só aceitam
pedidos do próprio computador: ninguém de fora liga o seu microfone.

## Palavra "Alfred": como funciona e como deixar mais leve

Hoje o Alfred reconhece "Alfred" usando o próprio faster-whisper em trechos
curtos de áudio (só quando há som). Funciona em português sem treino nenhum
(medido com vozes sintéticas: 15/15 acertos, 0/15 falsos alarmes), mas usa
mais processador do que um detector dedicado.

Para trocar por um detector dedicado do **openWakeWord** (muito mais leve):

1. Abra o notebook oficial de treino do openWakeWord no Google Colab
   (repositório dscripka/openWakeWord → `notebooks/automatic_model_training.ipynb`).
2. Use a palavra **"Alfred"** e rode todas as células (≈1 hora, grátis).
3. Baixe o arquivo `alfred.onnx` gerado e rode o Alfred com:
   `ALFRED_VOZ_MODELO_ATIVACAO=/caminho/alfred.onnx`.

> Os modelos *prontos* do openWakeWord ("hey jarvis", "alexa"...) têm licença
> **não comercial** (CC BY-NC-SA) e por isso não são usados. Um modelo treinado
> por você é seu.

## Licenças

faster-whisper (MIT), Kokoro (modelo Apache-2.0; kokoro-onnx MIT), openWakeWord — código (Apache-2.0),
sounddevice (MIT). **espeak-ng e phonemizer são GPL-3.0**: uso local não traz obrigações; se
um dia o módulo de voz for distribuído a clientes, avalie as obrigações da GPL.
