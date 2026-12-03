@echo off
rem Abre o sistema de logistica: liga em segundo plano (sem janela), se ainda nao
rem estiver ligado, e abre o navegador. Pode clicar quantas vezes quiser.
rem O sistema continua ligado depois de fechar o navegador. Para desligar: desligar.bat
chcp 65001 >nul
cd /d "%~dp0"
if not exist .venv\Scripts\pythonw.exe (
  echo Rode instalar.bat primeiro.
  pause
  exit /b 1
)
echo Ligando o sistema de logistica...
.venv\Scripts\python.exe scripts\vigia.py
echo Aguardando o sistema responder (na primeira vez pode levar 1 a 2 minutos)...
.venv\Scripts\python.exe scripts\vigia.py --esperar
if errorlevel 1 (
  echo.
  echo [AVISO] O sistema nao respondeu. Veja logs\vigia.log e logs\servidor.log
  pause
  exit /b 1
)
start "" http://localhost:8000
