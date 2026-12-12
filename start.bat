@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Follow README.md first to create the virtual environment and configure MySQL.
  pause
  exit /b 1
)
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
pause
