@echo off
chcp 65001 >nul
title Alfred
cd /d "%~dp0"

rem Instalacoes feitas antes da marca existir: se tudo ja importa, cria a marca.
if not exist ".venv-voz\instalacao-concluida.txt" if exist ".venv-voz\Scripts\python.exe" (
  ".venv-voz\Scripts\python.exe" -c "import pandas, fastapi, uvicorn, sounddevice, faster_whisper, kokoro_onnx" >nul 2>&1 && echo ok> ".venv-voz\instalacao-concluida.txt"
)
if not exist ".venv-voz\instalacao-concluida.txt" (
  echo  A instalacao ainda nao terminou. Espere a janela do instalador
  echo  mostrar "Pronto!" ou, se ela ja fechou, de dois cliques em
  echo  "instalar-voz-windows.bat" de novo.
  pause
  exit /b 1
)

rem Chave da Anthropic (IA): pedida uma unica vez e guardada so neste usuario do Windows.
if "%ANTHROPIC_API_KEY%"=="" (
  echo.
  echo  Cole a sua chave da Anthropic ^(comeca com sk-ant-^) e aperte Enter.
  echo  Se nao tiver agora, so aperte Enter: o Alfred abre no modo limitado.
  set /p ANTHROPIC_API_KEY=  Chave: 
)
if not "%ANTHROPIC_API_KEY%"=="" setx ANTHROPIC_API_KEY "%ANTHROPIC_API_KEY%" >nul

set ALFRED_VOZ=1
rem Sem login (Supabase) neste computador: modo local, que so atende este proprio PC.
set ALFRED_MODO_LOCAL=1
echo.
echo  Abrindo o Alfred em http://127.0.0.1:8000/app ...
echo  Para fechar o Alfred, feche esta janela.
echo.
start "" cmd /c "timeout /t 6 >nul & start http://127.0.0.1:8000/app"
cd api
"..\.venv-voz\Scripts\python.exe" -m uvicorn index:app --host 127.0.0.1 --port 8000
echo.
echo  [PROBLEMA] O Alfred parou. Tire um print desta janela e mande para o Claude.
pause
