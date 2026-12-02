@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ============================================================
echo  [All X Accounts] Viral Top-Post Analysis and Recap Poster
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
    pause
    exit /b 1
)

echo Using Python: !PYTHON_CMD!
echo Step 1: Collecting latest PV and previewing analysis posts...
!PYTHON_CMD! x_analytics_bot.py --account all --collect --analyze --dry-run --headless
echo.
set /p CONFIRM="Post these viral analysis recaps to X now? (Y/N): "
if /i not "%CONFIRM%"=="Y" (
    echo Cancelled. No posts were sent.
    pause
    exit /b 0
)

echo.
echo Step 2: Posting viral analysis recaps to X...
!PYTHON_CMD! x_analytics_bot.py --account all --post-recap --headless
echo.
echo [DONE] Viral analysis recap posting complete!
pause
