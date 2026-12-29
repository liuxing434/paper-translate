@echo off
chcp 65001 >nul
setlocal
set "PYTHONIOENCODING=utf-8"
set "PYTHONUTF8=1"

set "PY="
py -3.12 -c "import sys" >nul 2>nul
if not errorlevel 1 set "PY=py -3.12"
if not defined PY (
    py -3 -c "import sys" >nul 2>nul
    if not errorlevel 1 set "PY=py -3"
)
if not defined PY (
    python -c "import sys" >nul 2>nul
    if not errorlevel 1 set "PY=python"
)
if not defined PY (
    python3 -c "import sys" >nul 2>nul
    if not errorlevel 1 set "PY=python3"
)
if not defined PY (
    echo.
    echo   Python was not found. Please install Python 3.12 from https://www.python.org/downloads/
    echo   and tick "Add python.exe to PATH" during setup, then try again.
    echo.
    if not "%NOPAUSE%"=="1" pause
    exit /b 1
)

%PY% "%~dp0launcher.py" "%~1" --plain --layout

set RC=%errorlevel%
echo.
if "%~1"=="" goto :quiet_done
if not "%RC%"=="0" (
    echo   Failed. See the message above.
) else (
    echo   Done. Output files are next to the PDF.
)
echo.
:quiet_done
if not "%NOPAUSE%"=="1" pause
endlocal & exit /b %RC%
