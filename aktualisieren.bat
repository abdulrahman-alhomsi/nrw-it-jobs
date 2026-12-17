@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Aenderungen zu GitHub hochladen ===
git add .
git commit -m "Power-BI-Bericht mit DAX-Measures hinzugefuegt"
git push
echo.
echo === Fertig ===
pause
