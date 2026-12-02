# Windows Task Scheduler 登録スクリプト
$ErrorActionPreference = "Stop"

$taskName = "X_AutoPost_Bot"
$baseDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$batchPath = Join-Path $baseDir "run_auto_follow.bat"

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host " ⏰ X自動運用 タスクスケジューラ登録スクリプト" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "実行バッチ: $batchPath"
Write-Host "作業ディレクトリ: $baseDir"

if (-not (Test-Path $batchPath)) {
    Write-Host "❌ エラー: $batchPath が見つかりません。" -ForegroundColor Red
    Exit 1
}

# 1日5回（ほぽりんとイケロの30分ずらし分散投稿）＋ 夜間オニゴン ＋ 欧米ピーク帯ソラ
# ほぽりん枠: 07:00, 10:00, 12:15, 18:00, 21:00
# イケロ枠 (30分ずらし): 07:30, 10:30, 12:45, 18:30, 21:30
# オニゴン枠: 22:30, 00:30
# 5号店ソラ枠 (欧米Xピーク): 09:00 (米国夜 NY19:00/LA16:00), 22:00 (米欧重複 NY08:00/欧州13-14:00)
$times = @("07:00", "07:30", "09:00", "10:00", "10:30", "12:15", "12:45", "18:00", "18:30", "21:00", "21:30", "22:00", "22:30", "00:30")
$triggers = @()
foreach ($t in $times) {
    $triggers += New-ScheduledTaskTrigger -Daily -At $t
    Write-Host "  ・スケジュールトリガー追加: 毎日 $t" -ForegroundColor Green
}

$action = New-ScheduledTaskAction -Execute $batchPath -Argument "--headless" -WorkingDirectory $baseDir
$settings = New-ScheduledTaskSettingsSet -WakeToRun -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 25)

# 現在のユーザー権限かつ最上位特権で登録
$principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Highest

try {
    # 既存タスクがあれば上書き
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue
    Register-ScheduledTask -TaskName $taskName -Trigger $triggers -Action $action -Settings $settings -Principal $principal -Description "X (Twitter) ほぽりん・イケロ・オニゴン・5号店ソラ（欧米ピーク）自動分散投稿ボット"
    Write-Host ""
    Write-Host "🎉 成功: タスクスケジューラに「$taskName」を正常に登録しました！" -ForegroundColor Green
    Write-Host "   - ほぽりん: 07:00, 10:00, 12:15, 18:00, 21:00"
    Write-Host "   - イケロ (30分ずらし): 07:30, 10:30, 12:45, 18:30, 21:30"
    Write-Host "   - 5号店ソラ (@SoraJapanNote・欧米ピーク): 09:00, 22:00"
    Write-Host "   - オニゴン: 22:30, 00:30"
    # 週次バズレポート（毎週土曜 09:05 JST — 09:00ソラ投稿とChrome競合を避けるため5分ずらし）
    $weeklyBatch = Join-Path $baseDir "run_weekly_report_now.bat"
    if (Test-Path $weeklyBatch) {
        $weeklyTaskName = "X_WeeklyViralReport"
        $weeklyTrigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Saturday -At "09:05"
        $weeklyAction = New-ScheduledTaskAction -Execute $weeklyBatch -Argument "--auto" -WorkingDirectory $baseDir
        Unregister-ScheduledTask -TaskName $weeklyTaskName -Confirm:$false -ErrorAction SilentlyContinue
        Register-ScheduledTask -TaskName $weeklyTaskName -Trigger $weeklyTrigger -Action $weeklyAction -Settings $settings -Principal $principal -Description "毎週土曜09:05 全XアカウントPV分析→非公開ページ公開→週次レポートメール送信"
        Write-Host "   - 週次バズレポート送信: 毎週土曜 09:05 JST ($weeklyTaskName)" -ForegroundColor Cyan
    }

    # Yes承認監視タスク（1時間おきに軽量チェックし、Yesが押されていればX分析投稿を自動実行）
    $approveBatch = Join-Path $baseDir "check_weekly_approval.bat"
    if (Test-Path $approveBatch) {
        $approveTaskName = "X_WeeklyApprovalWatcher"
        $approveTrigger = New-ScheduledTaskTrigger -Once -At (Get-Date).Date.AddMinutes(15) -RepetitionInterval (New-TimeSpan -Hours 1) -RepetitionDuration (New-TimeSpan -Days 3650)
        $approveAction = New-ScheduledTaskAction -Execute $approveBatch -Argument "--auto" -WorkingDirectory $baseDir
        $approveSettings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 15)
        Unregister-ScheduledTask -TaskName $approveTaskName -Confirm:$false -ErrorAction SilentlyContinue
        Register-ScheduledTask -TaskName $approveTaskName -Trigger $approveTrigger -Action $approveAction -Settings $approveSettings -Principal $principal -Description "週次レポートのYes承認を検知し、承認済みX分析投稿を自動実行"
        Write-Host "   - Yes承認ウォッチャー: 毎時15分 ($approveTaskName)" -ForegroundColor Cyan
    }

    Write-Host "   - PCがスリープしていても自動で復帰して実行されます（WakeToRun有効）。"
    Write-Host "   - 実行ログは $baseDir\logs\x_bot.log に蓄積されます。"
} catch {
    Write-Host "⚠️ タスク登録中にエラーが発生しました: $_" -ForegroundColor Yellow
    Write-Host "管理者として実行（右クリックして「管理者として実行」）をお試しください。" -ForegroundColor Yellow
    Exit 1
}
