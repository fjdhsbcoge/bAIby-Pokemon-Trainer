@echo off
setlocal EnableDelayedExpansion

REM Go to the folder this batch file is in
cd /d "%~dp0"

title bAIby Ladder Grinder
color 0A

REM --- Check if venv exists ---
if not exist "venv" (
    echo ERROR: Virtual environment not found!
    echo.
    echo Run setup.bat first to install everything.
    pause
    exit /b 1
)

call venv\Scripts\activate.bat

REM --- Check if poke-env is installed ---
python -c "import poke_env" >nul 2>&1
if errorlevel 1 (
    echo.
    echo poke-env is NOT installed. Installing now...
    echo This will take a minute...
    echo.
    python -m pip install poke-env
    if errorlevel 1 (
        echo.
        echo ERROR: Failed to install poke-env.
        echo Try manually:
        echo   venv\Scripts\activate ^&^& pip install poke-env
        pause
        exit /b 1
    )
    echo poke-env installed successfully!
    echo.
)

echo.
echo ============================================
echo  bAIby Ladder Grinder
echo ============================================
echo.
echo Your bAIby will fight ranked battles on
echo Pokemon Showdown and climb the ladder!
echo.
echo --------------------------------------------
echo.

REM --- Choose bAIby ---
set /p BAIBY="Your bAIby name [TobeeeRi]: "
if "!BAIBY!"=="" set BAIBY=TobeeeRi

REM --- Showdown login ---
echo.
echo You must log into your Showdown account for ranked battles.
set /p USERNAME="Your Showdown username: "
if "!USERNAME!"=="" (
    echo Username is required!
    pause
    exit /b 1
)
set /p PASSWORD="Your Showdown password: "
if "!PASSWORD!"=="" (
    echo Password is required!
    pause
    exit /b 1
)

REM --- Format ---
echo.
echo Battle formats:
echo   [1] Gen 3 OU (Classic! - DEFAULT)
echo   [2] Gen 3 Random Battle
echo   [3] Gen 9 OU (OverUsed)
echo   [4] Gen 9 Random Battle
echo   [5] Gen 9 UU (UnderUsed)
echo   [6] Gen 9 Anything Goes
echo.
set /p FCHOICE="Choose format (1-6) [1]: "

set FORMAT=gen3ou
if "!FCHOICE!"=="2" set FORMAT=gen3randombattle
if "!FCHOICE!"=="3" set FORMAT=gen9ou
if "!FCHOICE!"=="4" set FORMAT=gen9randombattle
if "!FCHOICE!"=="5" set FORMAT=gen9uu
if "!FCHOICE!"=="6" set FORMAT=gen9anythinggoes

REM --- Battles ---
echo.
set /p BATTLES="How many battles? [50]: "
if "!BATTLES!"=="" set BATTLES=50

echo.
echo --------------------------------------------
echo !BAIBY! is grinding the ladder!
echo Account: !USERNAME!
echo Format: !FORMAT!
echo Battles: !BATTLES!
echo --------------------------------------------
echo.
echo Press Ctrl+C to stop at any time.
echo Your rating will be saved when you stop.
echo.
pause

python -m baiby ladder --name "!BAIBY!" --username "!USERNAME!" --password "!PASSWORD!" --format !FORMAT! --battles !BATTLES!

echo.
echo --------------------------------------------
echo Session ended!
echo Check your Showdown rating at:
echo https://pokemonshowdown.com/ladder/!FORMAT!
echo --------------------------------------------
echo.
pause
