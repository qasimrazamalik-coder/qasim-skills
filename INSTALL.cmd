@echo off
cd /d "%~dp0"
where python >nul 2>nul && (python tools\install.py) || (py tools\install.py)
pause
