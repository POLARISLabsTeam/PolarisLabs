@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto install
py -3.12 -m venv .venv
if errorlevel 1 goto fail
:install
.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
if errorlevel 1 goto fail
set DB_ENGINE=sqlite
.venv\Scripts\python.exe manage.py migrate
if errorlevel 1 goto fail
.venv\Scripts\python.exe manage.py seed_demo
if errorlevel 1 goto fail
echo Open http://127.0.0.1:8000/ in your browser.
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
goto end
:fail
echo Setup could not finish. Read the error above and the troubleshooting section in README.md.
:end
pause
endlocal
