@echo off
rem Run MathOS from source. Add --dev to open the UI in a browser with DevTools.
cd /d "%~dp0"
if exist .venv\Scripts\activate.bat call .venv\Scripts\activate.bat
python -m mathos %*
