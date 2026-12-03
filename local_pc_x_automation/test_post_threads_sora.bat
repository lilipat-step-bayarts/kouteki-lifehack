@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ============================================================
echo  [Store 5: Sora @sorajapannote] Threads Test Post
echo  * Posts 1 article (unique image + auto-reply with blog URL)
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
echo Sending 1 test post to Threads (@sorajapannote)...
echo.
!PYTHON_CMD! threads_browser_bot.py --force
echo.
echo [DONE] Test post finished. Check https://www.threads.com/@sorajapannote
pause
