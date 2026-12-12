# BioTrack BWMS - SQLite local demo

## Start from VS Code on Windows

1. Open this entire folder in VS Code (the one containing manage.py).
2. Open Terminal > New Terminal.
3. Run `.\start-demo.bat`.
4. Wait for "Starting development server at http://127.0.0.1:8000/".
5. Open http://127.0.0.1:8000/ in your browser. Keep the terminal running.

Alternatively use Terminal > Run Task > Start BioTrack (SQLite), or double-click start-demo.bat in File Explorer. No Live Server / Go Live extension is needed: Django serves both the HTML page and its Python API.

Install Python 3.10-3.14 (Python 3.12 is a suitable option). The launcher uses the installed Python launcher, or python when py is unavailable; it no longer requires an exact 3.12 installation. Internet access is required to install packages on first startup.

SQLite is now the default database. No MySQL installation or database credentials are needed. Data is stored in db.sqlite3 in this folder. Startup creates tables and seeds a fresh empty database. If application records already exist, seeding is skipped so restarting does not reset data or passwords.

## Demo accounts for THIS version

| Role | Username | Password |
|---|---|---|
| Supervisor | admin | admin123 |
| Hospital Staff | staff | staff123 |
| Sanitation Staff | sanitation | staff123 |

Enter only username and password. The server returns the role stored on that account; there is no role dropdown. These differ from the earlier BioTrack project's accounts.

## Manual PowerShell setup

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:DB_ENGINE = "sqlite"
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_biotrack
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

For later starts, run start-demo.bat or just the last command (SQLite is the default unless overridden in your environment or .env). No activation script is required.

If port 8000 is occupied, stop the other server or use `manage.py runserver 127.0.0.1:8001` and browse to port 8001.

## Tests

```powershell
$env:DB_ENGINE = "sqlite"
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test core
```

Tests use a separate temporary database. They cover the SQLite connection, migrations/seed, all three demo logins, invalid credentials, health/state/summary APIs, persistence, and preservation of existing data during seeding.

## Optional MySQL mode

Install requirements-mysql.txt instead, copy .env.example to .env, set DB_ENGINE=mysql, and configure MYSQL_DATABASE, MYSQL_USER, MYSQL_PASSWORD, MYSQL_HOST and MYSQL_PORT for an existing MySQL database. Then migrate and seed with that configuration. The SQLite launcher always overrides DB_ENGINE to sqlite. Switching the engine does not copy data between databases.

## Scope

This change adapts the supplied BioTrack Pro project to SQLite and adds local startup support. It does not merge it with the earlier BioTrack application. This supplied version's APIs currently lack server-side session/role authorization and its sync endpoint replaces supplied datasets. Keep it as a localhost demo with fictional data; it is not ready for public deployment. SQLite conversion does not correct those pre-existing authorization limitations.
