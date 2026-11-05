@echo off
chcp 65001 >nul
title Alfred - instalando a voz
cd /d "%~dp0"
echo.
echo  ============================================
echo   Instalando o Alfred com voz neste computador
echo  ============================================
echo.

py -3.11 --version >nul 2>&1
if errorlevel 1 (
  echo  [PROBLEMA] O Python 3.11 nao foi encontrado.
  echo  Instale o Python 3.11 pelo link do passo a passo, marcando
  echo  "Add python.exe to PATH", e depois de dois cliques neste arquivo de novo.
  echo.
  pause
  exit /b 1
)

if not exist ".venv-voz\Scripts\python.exe" (
  echo  Criando a pasta de instalacao...
  py -3.11 -m venv .venv-voz
)

echo  Baixando e instalando os componentes. Isso pode levar de 10 a 30 minutos
echo  na primeira vez. Nao feche esta janela.
echo.
".venv-voz\Scripts\python.exe" -m pip install --upgrade pip
".venv-voz\Scripts\python.exe" -m pip install -r requirements.txt -r requirements-voz.txt uvicorn
if errorlevel 1 (
  echo.
  echo  [PROBLEMA] A instalacao falhou. Tire um print desta janela e mande para o Claude.
  pause
  exit /b 1
)

echo ok> ".venv-voz\instalacao-concluida.txt"
echo.
echo  ============================================
echo   Pronto! Agora de dois cliques em
echo   "iniciar-alfred-windows.bat" para abrir o Alfred.
echo  ============================================
echo.
pause
