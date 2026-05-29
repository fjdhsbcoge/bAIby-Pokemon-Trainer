@echo off
chcp 65001 >nul
title bAIby Pokemon Trainer - Setup
color 0B
cls

echo.
echo ============================================
echo  bAIby Pokemon Trainer - Easy Installer
echo ============================================
echo.

REM --- Check Python ---
echo [1/5] Checking Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo ERROR: Python NOT found!
    echo.
    echo Please install Python 3.10+ from:
    echo https://www.python.org/downloads/
    echo.
    echo IMPORTANT: During install, CHECK these boxes:
    echo   [x] "Add Python to PATH"
    echo   [x] "Use admin privileges"
    echo.
    pause
    exit /b 1
)
python --version
echo    OK
echo.

REM --- Create venv ---
echo [2/5] Creating virtual environment...
if exist "venv" (
    echo    Already exists. Skipping.
) else (
    python -m venv venv
    echo    Done.
)
echo.

REM --- Activate ---
echo [3/5] Activating environment...
call venv\Scripts\activate.bat
echo    Done.
echo.

REM --- Install ---
echo [4/5] Installing packages (this takes a few minutes)...
echo.
python -m pip install --upgrade pip -q

echo    - base package...
python -m pip install -e . -q 2>nul
if errorlevel 1 (
    python -m pip install requests -q
)

echo    - Pokemon Showdown support...
python -m pip install poke-env -q 2>nul
if errorlevel 1 (
    echo    WARNING: PokeEnv install failed. Try manually:
    echo       venv\Scripts\activate ^&^& pip install poke-env
) else (
    echo    OK
)
echo.

REM --- Done ---
echo ============================================
echo  Setup Complete!
echo ============================================
echo.
echo Next steps:
echo.
echo   1. Edit my_team.txt with your Pokemon team
echo   2. Double-click create_baiby.bat  (create your AI)
echo   3. Double-click grind_ladder.bat  (battle!)
echo   4. Double-click show_baiby.bat    (view stats)
echo.
echo For help, see README.md
echo.
pause
