@echo off
chcp 65001 > nul
setlocal

cd /d "%~dp0"
echo ====================================================================
echo 🔄 GitHubから最新プログラム（自動いいね機能など）を取得・更新中...
echo ====================================================================

git pull origin main

if %ERRORLEVEL% equ 0 (
    echo.
    echo ✅ 最新コードの同期が正常に完了しました！
) else (
    echo.
    echo ⚠️ git pull でエラーが発生しました。
    echo 変更がローカルにある場合は `git stash` してから再試行してください。
)

echo.
echo 5秒後に自動で閉じます...
timeout /t 5 > nul
