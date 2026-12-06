@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  where py >nul 2>nul
  if errorlevel 1 (python -m venv .venv) else (py -3 -m venv .venv)
  if errorlevel 1 goto failed
)
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto failed
.venv\Scripts\python.exe create_galaxy_world_editorial.py %*
if errorlevel 1 goto failed
echo Done. See ..\outputs\galaxy_world_film\editorial.
pause
exit /b 0
:failed
echo Film build failed. See the message above.
pause
exit /b 1
