@echo off
REM ===== Kavach launcher (Windows) — double-click to start the server =====
cd /d "%~dp0"
echo.
echo  ====================================================
echo   KAVACH - starting. First run installs packages.
echo   Leave this window open while you use the app.
echo  ====================================================
echo.

REM Pick the Python launcher
where py >nul 2>nul && (set "PY=py") || (set "PY=python")

REM Create the virtual environment once
if not exist ".venv\Scripts\activate.bat" (
    echo  [1/4] Creating virtual environment...
    %PY% -m venv .venv
)

echo  [2/4] Activating environment...
call ".venv\Scripts\activate.bat"

REM Pre-seed Streamlit's first-run email prompt so it never blocks
if not exist "%USERPROFILE%\.streamlit" mkdir "%USERPROFILE%\.streamlit"
> "%USERPROFILE%\.streamlit\credentials.toml" echo [general]
>> "%USERPROFILE%\.streamlit\credentials.toml" echo email = ""

echo  [3/4] Installing requirements (first time only, ~1-2 min)...
python -m pip install --upgrade pip >nul 2>nul
pip install -r requirements.txt

echo  [4/4] Launching Kavach in your browser at http://localhost:8501 ...
echo.
streamlit run app.py

echo.
echo  Kavach stopped. Press any key to close this window.
pause >nul
