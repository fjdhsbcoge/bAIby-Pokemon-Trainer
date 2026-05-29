@echo off
setlocal EnableDelayedExpansion

cd /d "%~dp0"

title bAIby Editor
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
echo  bAIby Personality Editor
echo ============================================
echo.
echo Tweak your existing bAIby's personality traits!
echo.

python edit_personality.py

echo.
pause
