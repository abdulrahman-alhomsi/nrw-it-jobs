@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Anaconda aktivieren ===
call "%USERPROFILE%\anaconda3\Scripts\activate.bat"

echo.
echo === Dashboard erstellen ===
python 04_dashboard_erstellen.py

echo.
echo === Git einrichten ===
git config --global user.name "Abdul Rahman Alhomsi"
git config --global user.email "ahomsi716@gmail.com"
if not exist .git git init
git add .
git commit -m "IT-Stellenmarkt NRW: Datenanalyse mit Python, SQL und Dashboard"
git branch -M main
git remote remove origin 2>nul
git remote add origin https://github.com/abdulrahman-alhomsi/nrw-it-jobs.git

echo.
echo === Hochladen zu GitHub (eventuell oeffnet sich ein Anmeldefenster) ===
git push -u origin main

echo.
echo === Fertig ===
pause
