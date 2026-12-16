@echo off
REM Double-click this file to open your job dashboard.
cd /d "%~dp0"
echo Installing or updating what the dashboard needs (first time takes a minute)...
python -m pip install -q -r requirements.txt
python -m agent.dashboard
pause
