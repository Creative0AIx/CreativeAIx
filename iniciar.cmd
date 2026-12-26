@echo off
rem Um clique: instala na primeira vez e abre o Creative AIx.
setlocal
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" goto preparar
"%PY%" -c "import sys, importlib.util as u; sys.exit(not all(map(u.find_spec, ('PySide6', 'anthropic', 'ctranslate2', 'openpyxl'))))" && goto abrir
:preparar
echo Preparando o Creative AIx. Na primeira vez leva alguns minutos e precisa de internet.
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\setup.ps1"
if errorlevel 1 (
  echo.
  echo A instalacao nao terminou. Leia a mensagem acima.
  pause
  exit /b 1
)
:abrir
"%PY%" "app\main.py"
if errorlevel 1 pause
