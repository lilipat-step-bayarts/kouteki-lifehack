@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

if not exist logs mkdir logs
set "LOGFILE=logs\threads_bot.log"

echo ============================================================ >> "%LOGFILE%"
echo [%DATE% %TIME%] Threads Sora Auto-Post Start (Args: %*) >> "%LOGFILE%"
echo ============================================================ >> "%LOGFILE%"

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
    echo [ERROR] Python was not found on this PC. >> "%LOGFILE%"
    echo [ERROR] Python was not found on this PC.
    exit /b 1
)

echo [INFO] Running threads_browser_bot.py %*
!PYTHON_CMD! threads_browser_bot.py %* >> "%LOGFILE%" 2>&1
set "EXITCODE=%ERRORLEVEL%"

echo [%DATE% %TIME%] Threads Sora Auto-Post End (ExitCode: %EXITCODE%) >> "%LOGFILE%"
echo. >> "%LOGFILE%"

if "%1"=="--headless" exit /b %EXITCODE%
echo [DONE] Finished with exit code %EXITCODE%. See logs\threads_bot.log for details.
pause
exit /b %EXITCODE%
