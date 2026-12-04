@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo  Syncing latest X bot and analytics scripts from GitHub
echo  * Keeps browser_profiles and local_x_state.json untouched
echo ============================================================
echo.

set "BASE_URL=https://raw.githubusercontent.com/lilipat-step-bayarts/kouteki-lifehack/main/local_pc_x_automation"
set "FAIL_COUNT=0"

call :download x_browser_bot.py
call :download threads_browser_bot.py
call :download x_analytics_bot.py
call :download weekly_report_sender.py
call :download weekly_report_config.example.json
call :download register_scheduler.ps1
call :download setup_windows_scheduler.bat
call :download login_store5_only.bat
call :download test_post_store5.bat
call :download login_threads_sora.bat
call :download test_post_threads_sora.bat
call :download run_threads_sora.bat
call :download sync_threads_report.bat
call :download run_analytics_report.bat
call :download post_viral_analysis.bat
call :download setup_weekly_report.bat
call :download run_weekly_report_now.bat
call :download check_weekly_approval.bat
call :download STORE5_SORA_HANDOVER.md
call :download LOCAL_PC_SYNC_SPEC.md

echo.
if exist "apply_local_patches.py" (
    echo [INFO] Local apply_local_patches.py detected. Re-applying local safeguards...
    set "PY_PATCH="
    where python >nul 2>&1
    if not errorlevel 1 set "PY_PATCH=python"
    if not defined PY_PATCH where py >nul 2>&1
    if not defined PY_PATCH if not errorlevel 1 set "PY_PATCH=py -3"
    if defined PY_PATCH (
        %PY_PATCH% apply_local_patches.py
    ) else (
        echo [WARN] Python not found in PATH. Please run apply_local_patches.py manually if needed.
    )
    echo.
)

if "%FAIL_COUNT%"=="0" (
    echo [DONE] All files updated successfully!
) else (
    echo [WARN] %FAIL_COUNT% files failed to download. Check your internet connection.
)
echo.
pause
exit /b 0

:download
set "FNAME=%~1"
echo Downloading %FNAME% ...
where curl.exe >nul 2>&1
if not errorlevel 1 (
    curl.exe -f -s -S -L -o "%FNAME%" "%BASE_URL%/%FNAME%"
    if not errorlevel 1 (
        echo   [OK] %FNAME%
        exit /b 0
    )
)
powershell -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri '%BASE_URL%/%FNAME%' -OutFile '%FNAME%' -UseBasicParsing"
if errorlevel 1 (
    echo   [FAILED] %FNAME%
    set /a FAIL_COUNT+=1
    exit /b 1
)
echo   [OK] %FNAME%
exit /b 0
