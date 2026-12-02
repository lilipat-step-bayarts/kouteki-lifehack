@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ============================================================
echo  [Weekly X Viral Report] Collect PV, Publish Private Page, Email
echo ============================================================
echo.

set "PYTHON_CMD="
where python >nul 2>&1
if not errorlevel 1 set "PYTHON_CMD=python"
if not defined PYTHON_CMD where py >nul 2>&1
if not defined PYTHON_CMD if not errorlevel 1 set "PYTHON_CMD=py -3"
if not defined PYTHON_CMD if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set PYTHON_CMD="%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PYTHON_CMD if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" set PYTHON_CMD="%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if not defined PYTHON_CMD if exist "%ProgramFiles%\Python312\python.exe" set PYTHON_CMD="%ProgramFiles%\Python312\python.exe"
if not defined PYTHON_CMD if exist "%ProgramFiles%\Python311\python.exe" set PYTHON_CMD="%ProgramFiles%\Python311\python.exe"

if not defined PYTHON_CMD (
    echo [ERROR] Python was not found on this PC.
    if not "%1"=="--auto" pause
    exit /b 1
)

if "%1"=="--skip-collect" (
    !PYTHON_CMD! weekly_report_sender.py --send-weekly --skip-collect
) else (
    !PYTHON_CMD! weekly_report_sender.py --send-weekly
)

echo.
if not "%1"=="--auto" pause
