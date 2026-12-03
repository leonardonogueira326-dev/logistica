@echo off
rem Desliga o sistema que roda em segundo plano (sem janela).
rem Para ligar de novo: ligar_sozinho.bat (ou reinicie o PC).
cd /d "%~dp0"
.venv\Scripts\python.exe scripts\vigia.py --desligar
ping -n 4 127.0.0.1 >nul
