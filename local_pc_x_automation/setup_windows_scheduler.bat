@echo off
cd /d "%~dp0"

echo ============================================================
echo  [Windows] X Auto-Post and Weekly Report Scheduler Setup
echo ============================================================
echo  - Store 1 (Hoporin): 07:00, 10:00, 12:15, 18:00, 21:00
echo  - Store 2 (Ikero)  : 07:30, 10:30, 12:45, 18:30, 21:30
echo  - Store 3 (Onigon) : 22:30, 00:30
echo  - Store 5 (Sora)   : 09:00, 22:00
echo  - Weekly Viral Mail: Every Saturday 09:05 JST
echo  - Yes Watcher      : Every 1 hour
echo ============================================================
echo.

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0register_scheduler.ps1"

echo.
pause
