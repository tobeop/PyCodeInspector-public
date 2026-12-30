@echo off
setlocal
cd /d "%~dp0"
if not exist ".local" mkdir ".local"
set "TEMP=%CD%\.local"
set "TMP=%TEMP%"
set "HOME=%TEMP%"
set "PIP_CACHE_DIR=%TEMP%\pip"
set "PYTHONUTF8=1"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"
if not exist ".venv\Scripts\python.exe" (
    py -3.11 -B -m venv .venv
    if errorlevel 1 goto failed
)
set "USERPROFILE=%TEMP%"
".venv\Scripts\python.exe" -c "import streamlit, plotly, pandas, jinja2, pytest, radon, ruff" 2>nul
if errorlevel 1 (
    if exist ".local\wheels\*.whl" (
        ".venv\Scripts\python.exe" -m pip install --no-index --find-links ".local\wheels" -r requirements.txt
    ) else (
        ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    )
    if errorlevel 1 goto failed
)
echo Open http://127.0.0.1:8501
".venv\Scripts\python.exe" -m streamlit run app.py --server.port 8501
if errorlevel 1 goto failed
exit /b 0
:failed
echo Startup failed. Check Python 3.11, network and port 8501.
pause
exit /b 1
