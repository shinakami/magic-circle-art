@echo off
cd /d "%~dp0"
echo Close the app before updating. Local upstream edits will be overwritten.
".venv\Scripts\python.exe" sync_source.py
pause
