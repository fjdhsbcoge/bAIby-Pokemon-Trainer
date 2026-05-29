@echo off
setlocal EnableDelayedExpansion

cd /d "%~dp0"

title bAIby Stats
color 0B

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
echo  bAIby Stats Viewer
echo ============================================
echo.

REM --- List available ---
echo Your bAIbies:
echo --------------------------------------------
python -m baiby list
echo.

REM --- Choose ---
set /p NAME="Enter bAIby name to view [TobeeeRi]: "
if "!NAME!"=="" set NAME=TobeeeRi

echo.
python -m baiby show --name "!NAME!"

echo.
pause
