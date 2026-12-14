@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  where py.exe >nul 2>&1
  if errorlevel 1 (
    python -m venv .venv
  ) else (
    py -3 -m venv .venv
  )
  if errorlevel 1 goto :failed
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :failed
echo Instalacion terminada. Abre iniciar.cmd.
exit /b 0
:failed
echo No se pudo instalar. Comprueba que Python 3.12 o superior este instalado.
pause
exit /b 1
