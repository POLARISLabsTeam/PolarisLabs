@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto install
where py >nul 2>nul
if errorlevel 1 goto usepython
py -3 -m venv .venv
if errorlevel 1 goto fail
goto install
:usepython
python -m venv .venv
if errorlevel 1 goto fail
:install
.venv\Scripts\python.exe -c "import sys; assert (3,10) <= sys.version_info[:2] <= (3,14), 'Use Python 3.10 through 3.14 for this Django version.'"
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
set DB_ENGINE=sqlite
.venv\Scripts\python.exe manage.py migrate --noinput
if errorlevel 1 goto fail
.venv\Scripts\python.exe manage.py seed_biotrack
if errorlevel 1 goto fail
echo.
echo Open http://127.0.0.1:8000/ in your browser.
echo Keep this terminal open. Press Ctrl+C to stop the server.
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
if errorlevel 1 goto fail
goto end
:fail
echo.
echo Startup failed. Read the error above and README.md.
pause
:end
endlocal
