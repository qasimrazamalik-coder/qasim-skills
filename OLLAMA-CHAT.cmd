@echo off
cd /d "%~dp0"
set "TASK="
set /p TASK=What do you want to make? 
if not defined TASK exit /b
where python >nul 2>nul && (python tools\ask.py) || (py tools\ask.py)
pause
