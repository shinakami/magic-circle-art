@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -c "import pygame, moderngl, numpy, resvg_py, PIL, imageio_ffmpeg" >nul 2>&1
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto failed
)
if not exist "upstream\SOURCE.json" (
    ".venv\Scripts\python.exe" sync_source.py
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" app.py %*
if errorlevel 1 goto failed
exit /b 0
:failed
echo Application failed. Please read the error above.
pause
exit /b 1
