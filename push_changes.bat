@echo off
cd /d C:\Damian\garmin-dashboard
set /p msg="Wpisz krotki opis zmian: "
git pull --rebase
git add .
git commit -m "%msg%"
git push
pause