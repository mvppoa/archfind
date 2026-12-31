@echo off
rem Opens the site on this PC only, with the search inside the saved documents. Close this window to stop it.
cd /d "%~dp0"
start "" http://localhost:8321
".venv\Scripts\python.exe" -X utf8 -B tools\servidor.py 8321
if errorlevel 1 pause
