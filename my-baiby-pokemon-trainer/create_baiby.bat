@echo off
setlocal EnableDelayedExpansion

cd /d "%~dp0"

title bAIby Creator
color 0E

REM --- Check venv ---
if not exist "venv" (
    echo ERROR: Run setup.bat first!
    pause
    exit /b 1
)

call venv\Scripts\activate.bat

python -c "import baiby" >nul 2>&1
if errorlevel 1 (
    echo Installing package...
    pip install -e . -q
)

echo.
echo ============================================
echo  bAIby Creator
echo ============================================
echo.

REM Launch the interactive personality creator
python create_personality.py

echo.
pause
