# Windows Task Scheduler Registration Script (Pure ASCII / Zero Mojibake)
$ErrorActionPreference = "Stop"

$taskName = "X_AutoPost_Bot"
$baseDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$batchPath = Join-Path $baseDir "run_auto_follow.bat"

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host " X Auto-Post and Weekly Report Task Scheduler Setup" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Target batch: $batchPath"
Write-Host "Working dir : $baseDir"

if (-not (Test-Path $batchPath)) {
    Write-Host "[ERROR] Not found: $batchPath" -ForegroundColor Red
    Exit 1
}

# Daily X posting slots (JST):
# Store 1 Hoporin : 07:00, 10:00, 12:15, 18:00, 21:00
# Store 2 Ikero   : 07:30, 10:30, 12:45, 18:30, 21:30
# Store 3 Onigon  : 22:30, 00:30
# Store 5 Sora    : 09:00 (US peak), 22:00 (EU/US overlap peak)
$times = @("07:00", "07:30", "09:00", "10:00", "10:30", "12:15", "12:45", "18:00", "18:30", "21:00", "21:30", "22:00", "22:30", "00:30")
$triggers = @()
foreach ($t in $times) {
    $triggers += New-ScheduledTaskTrigger -Daily -At $t
    Write-Host "  + Daily trigger added: $t" -ForegroundColor Green
}

$action = New-ScheduledTaskAction -Execute $batchPath -Argument "--headless" -WorkingDirectory $baseDir
$settings = New-ScheduledTaskSettingsSet -WakeToRun -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 25)
$principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Highest

try {
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue
    Register-ScheduledTask -TaskName $taskName -Trigger $triggers -Action $action -Settings $settings -Principal $principal -Description "X Auto-Post Bot for Store 1, 2, 3, and 5 (Sora)"
    Write-Host ""
    Write-Host "[OK] Registered daily task: $taskName" -ForegroundColor Green

    # Weekly Viral Report: Every Saturday at 09:05 JST
    $weeklyBatch = Join-Path $baseDir "run_weekly_report_now.bat"
    if (Test-Path $weeklyBatch) {
        $weeklyTaskName = "X_WeeklyViralReport"
        $weeklyTrigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Saturday -At "09:05"
        $weeklyAction = New-ScheduledTaskAction -Execute $weeklyBatch -Argument "--auto" -WorkingDirectory $baseDir
        Unregister-ScheduledTask -TaskName $weeklyTaskName -Confirm:$false -ErrorAction SilentlyContinue
        Register-ScheduledTask -TaskName $weeklyTaskName -Trigger $weeklyTrigger -Action $weeklyAction -Settings $settings -Principal $principal -Description "Weekly Saturday 09:05 JST X Viral Report Email and Private Dashboard Upload"
        Write-Host "[OK] Registered weekly report task: $weeklyTaskName (Every Saturday 09:05 JST)" -ForegroundColor Cyan
    } else {
        Write-Host "[WARN] Skipped weekly report task (run_weekly_report_now.bat not found)" -ForegroundColor Yellow
    }

    # Hourly Yes-Approval Watcher: checks every hour at :15
    $approveBatch = Join-Path $baseDir "check_weekly_approval.bat"
    if (Test-Path $approveBatch) {
        $approveTaskName = "X_WeeklyApprovalWatcher"
        $approveTrigger = New-ScheduledTaskTrigger -Once -At (Get-Date).Date.AddMinutes(15) -RepetitionInterval (New-TimeSpan -Hours 1) -RepetitionDuration (New-TimeSpan -Days 3650)
        $approveAction = New-ScheduledTaskAction -Execute $approveBatch -Argument "--auto" -WorkingDirectory $baseDir
        $approveSettings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 15)
        Unregister-ScheduledTask -TaskName $approveTaskName -Confirm:$false -ErrorAction SilentlyContinue
        Register-ScheduledTask -TaskName $approveTaskName -Trigger $approveTrigger -Action $approveAction -Settings $approveSettings -Principal $principal -Description "Hourly check for Yes approval on weekly viral report to trigger X recap posts"
        Write-Host "[OK] Registered approval watcher task: $approveTaskName (Every 1 hour)" -ForegroundColor Cyan
    } else {
        Write-Host "[WARN] Skipped approval watcher task (check_weekly_approval.bat not found)" -ForegroundColor Yellow
    }

    # Store 5 Sora Threads Auto-Post: Daily at 09:15 JST (US peak) and 22:15 JST (EU/US overlap)
    $threadsBatch = Join-Path $baseDir "run_threads_sora.bat"
    if (Test-Path $threadsBatch) {
        $threadsTaskName = "Threads_Sora_AutoPost"
        $threadsTriggers = @(
            (New-ScheduledTaskTrigger -Daily -At "09:15"),
            (New-ScheduledTaskTrigger -Daily -At "22:15")
        )
        $threadsAction = New-ScheduledTaskAction -Execute $threadsBatch -Argument "--headless" -WorkingDirectory $baseDir
        $threadsSettings = New-ScheduledTaskSettingsSet -WakeToRun -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 15)
        Unregister-ScheduledTask -TaskName $threadsTaskName -Confirm:$false -ErrorAction SilentlyContinue
        Register-ScheduledTask -TaskName $threadsTaskName -Trigger $threadsTriggers -Action $threadsAction -Settings $threadsSettings -Principal $principal -Description "Store 5 Sora (@sorajapannote) Threads Auto-Post Bot (09:15 and 22:15 JST)"
        Write-Host "[OK] Registered Threads task: $threadsTaskName (Daily 09:15 and 22:15 JST)" -ForegroundColor Cyan
    } else {
        Write-Host "[WARN] Skipped Threads task (run_threads_sora.bat not found)" -ForegroundColor Yellow
    }

    Write-Host ""
    Write-Host "============================================================" -ForegroundColor Green
    Write-Host " ALL TASKS REGISTERED SUCCESSFULLY!" -ForegroundColor Green
    Write-Host " - Daily X Auto-Post     : Store 1, 2, 3, and 5 (Sora 09:00 / 22:00)"
    Write-Host " - Daily Threads AutoPost: Store 5 Sora @sorajapannote (09:15 / 22:15)"
    Write-Host " - Weekly Viral Report   : Every Saturday 09:05 JST"
    Write-Host " - Yes Approval Watcher  : Every 1 hour"
    Write-Host "============================================================" -ForegroundColor Green
} catch {
    Write-Host "[ERROR] Failed to register tasks: $_" -ForegroundColor Red
    Write-Host "Please right-click setup_windows_scheduler.bat and choose 'Run as administrator'." -ForegroundColor Yellow
    Exit 1
}
