@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo  Syncing latest X bot & analytics scripts from GitHub
echo  * Keeps browser_profiles and local_x_state.json untouched
echo ============================================================
echo.

if exist ".git" (
    git pull origin main
) else (
    echo [INFO] Downloading latest files directly from GitHub...
    powershell -NoProfile -ExecutionPolicy Bypass -Command ^
      "$base='https://raw.githubusercontent.com/lilipat-step-bayarts/kouteki-lifehack/main/local_pc_x_automation/';" ^
      "$files=@('x_browser_bot.py','x_analytics_bot.py','register_scheduler.ps1','login_store5_only.bat','test_post_store5.bat','run_analytics_report.bat','post_viral_analysis.bat','STORE5_SORA_HANDOVER.md');" ^
      "foreach($f in $files){ Write-Host ('Downloading ' + $f); Invoke-WebRequest -Uri ($base + $f) -OutFile $f -UseBasicParsing }"
)

echo.
echo [DONE] Update complete!
pause
