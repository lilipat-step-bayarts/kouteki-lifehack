@echo off
chcp 65001 > nul
echo ========================================================
echo 【5号店 ソラ @SoraJapanNote 専用】初回ログイン保存
echo ========================================================
cd /d "%~dp0"
pip install playwright
playwright install chromium
echo.
echo 5号店（@SoraJapanNote）専用のブラウザ画面を開きます。
echo 開いたブラウザで @SoraJapanNote にログインしてから閉じてください。
python x_browser_bot.py --login --account store5_sora
echo.
echo 🎉 5号店（ソラ）のログイン保存が完了しました！
pause
