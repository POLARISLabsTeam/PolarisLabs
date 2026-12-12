# BioTrack - Biomedical Waste Management System

A complete local web application built from scratch using Python, Django, server-rendered HTML, CSS, JavaScript, and MySQL. No code from the previously uploaded ZIP is used.

## Start here (Windows)

Use **Python 3.12 (64-bit)** and **MySQL Server 8.0.11+ (8.4 recommended)**. MySQL Workbench is optional and is not the database server. Install Python from https://www.python.org/downloads/windows/ and MySQL Community Server from https://dev.mysql.com/downloads/mysql/. Select the Python launcher during installation.

Extract `BioTrack.zip`. Open **Command Prompt** inside the extracted `biotrack` folder (the folder containing `manage.py`). Commands below are for Command Prompt, not a Python interpreter.

### 1. Create a Python environment and install dependencies

```bat
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
copy .env.example .env
```

`requirements-lock.txt` records the exact versions used for this delivery; `requirements.txt` defines compatible package ranges. No Node.js or frontend build step is required.

### 2. Create the MySQL database and application user

Start the MySQL Windows service (usually `MySQL80` or `MySQL84`) using Windows Services. Open MySQL Command Line Client, or run:

```bat
mysql -u root -p
```

If `mysql` is not recognized, use MySQL Command Line Client from the Start menu, MySQL Workbench's SQL editor, or the executable's full path, for example:

```bat
"C:\Program Files\MySQL\MySQL Server 8.4\bin\mysql.exe" -u root -p
```

Run this SQL, replacing the example password in both SQL and `.env` with the same chosen password:

```sql
CREATE DATABASE biotrack CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'biotrack'@'localhost' IDENTIFIED BY 'ChangeThisDatabasePassword!';
GRANT ALL PRIVILEGES ON biotrack.* TO 'biotrack'@'localhost';
```

The application account has privileges only on its database. There is no need to grant global privileges. The script assumes a new database/user; if either already exists, configure the existing credentials instead.

### 3. Configure `.env`

Open `.env` in Notepad:

```bat
notepad .env
```

Set these values:

```dotenv
DEBUG=True
SECRET_KEY=local-demo-only-change-before-deployment-biotrack
ALLOWED_HOSTS=127.0.0.1,localhost
DB_ENGINE=mysql
DB_NAME=biotrack
DB_USER=biotrack
DB_PASSWORD=ChangeThisDatabasePassword!
DB_HOST=127.0.0.1
DB_PORT=3306
```

Use quotes around an environment value if it contains a `#` or spaces. `.env` is private configuration and is excluded from the project archive and Git.

### 4. Create tables, load demo data, and start

```bat
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py seed_demo
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Open **http://127.0.0.1:8000/**. Keep the terminal open. Press **Ctrl+C** to stop. On subsequent starts, run `start.bat` or the final command above. MySQL data persists between restarts.

`seed_demo` creates fictional data only in an empty application database. Re-running it leaves the seeded accounts and records unchanged; it never resets a password. Do not run `makemigrations` during normal setup: the initial migration is included.

## Demo accounts

| Role | Username | Password | Scope |
|---|---|---|---|
| Admin / Supervisor | `supervisor` | `BioTrackDemo!2026` | All hospitals and departments |
| Hospital Staff | `hospital` | `BioTrackDemo!2026` | City General Hospital / Emergency |
| Sanitation Staff | `sanitation` | `BioTrackDemo!2026` | Tasks assigned to Ravi Kumar |

Additional fictional accounts: `sanitation2`, `hospital_1_2`, `hospital_2_1`, `hospital_2_2`, `hospital_3_1`, and `hospital_3_2`, all with the same demo password. They support demonstrations of access isolation. The dataset contains 3 hospitals, 6 departments, 24 bins, 168 waste entries across 7 days, collection/disposal records, and a reported issue.

## Quick demo without MySQL

An explicitly optional **SQLite** mode lets you try the same application without installing a database server. It does not replace the MySQL configuration above.

From the extracted folder, double-click **`start-demo.bat`**. It creates `.venv` if needed, installs the locked dependencies, applies migrations, seeds the demo, and starts the server. Requires Python 3.12 and Internet access for the first dependency installation.

Or, after installing dependencies, run:

```bat
set DB_ENGINE=sqlite
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py seed_demo
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

SQLite stores data in `db.sqlite3`; MySQL uses the configured database. The two stores are separate. To return this Command Prompt to the MySQL configuration, run `set DB_ENGINE=` (clears the temporary override), then start again. In PowerShell use `$env:DB_ENGINE='sqlite'` and `Remove-Item Env:DB_ENGINE` instead.

## Demonstrate the complete workflow

1. Sign in as `hospital`. Select **Record waste**, choose a bin with capacity, enter a weight such as **1.25 kg**, and save.
2. In **Waste history**, use **Request** on that entry. Set a future local collection time. For special collection, tick the special checkbox and provide handling instructions.
3. Sign out and sign in as `supervisor`. In **Collections**, open the new request and assign it to **Ravi Kumar**.
4. Sign in as `sanitation`. Open the assigned collection, select **Start collection**, and enter the exact bin code printed in its details (for example `H1-EM-Y01`). Select **Mark collected**. The bin's available capacity updates.
5. If access is blocked or there is another problem, use **Report an issue** on the task. Supervisors can resolve it through **Issues**.
6. Sign in as `supervisor`. Open the collected task and enter a treatment facility, method, and certificate/manifest reference. Save the disposal record.
7. Review **Overview** and **Reports**. Choose a hospital, daily/monthly period and date, then **Generate report**. Download CSV, or use **Print / Save PDF** and select the browser's PDF destination.

The sidebar and landing route change by role. Direct URL access and form submissions are protected server-side, not merely hidden in the interface.

## Features and scope

- Exactly **three application roles** and **four biomedical waste categories**: Yellow, Red, White / translucent, Blue. Categories are database records with a database constraint restricting their codes; no extra category creation interface is provided.
- Supervisor: system-wide weight metrics, category breakdown, 7-day chart with an accessible values table, hospital/department/staff directories and creation forms, bin inventory, task assignment, disposal recording, issue resolution, recent activity, daily/monthly hospital reports.
- Hospital staff: only their assigned hospital **and department**; record waste, routine/special requests, task tracking, history, bins, and scoped reports. A hospital report includes all its departments when generated by a supervisor; a hospital staff report includes only that staff member's department.
- Sanitation staff: assigned tasks only; pending, today, completed and open issue counts, details, start/collect actions, bin code confirmation, issue reporting, and collection history.
- QR labels encode the bin code and can be downloaded as SVG and printed. A device QR reader or keyboard-wedge scanner can provide the code; manual entry works everywhere. There is **no in-browser camera scanner**, and knowing a bin code does not grant record access.
- Professional dark UI, mobile navigation, responsive layouts, keyboard access, labelled forms, validation errors, empty states, and print styles. No external CDN is needed.

## Data and workflow rules

`Hospital -> Department -> Bin -> WasteEntry -> CollectionRequest -> DisposalRecord`

`User` has one of three roles and optional organizational scope. `WasteCategory` identifies each bin's category. `Issue` belongs to a collection; `Activity` records workflow events.

Collection state progression:

```text
Awaiting assignment -> Assigned -> In progress -> Collected -> Disposed
                            \--------------------> Collected
```

One entry represents a weighed batch in one bin. Each entry can have **one collection request**, and every collected batch can have **one disposal record**. Partial collections/disposals and mixing categories inside a batch are deliberately not implemented. Assignment is a supervisor action; new requests appear in the supervisor queue immediately and on sanitation dashboards once assigned.

Positive weights and bin capacity are validated. Transactions and row locks serialize collection/assignment/disposal updates on MySQL. Bin load includes entries not yet collected, including entries with no request. Collection releases capacity; disposal remains independently recorded afterward. Duplicate and out-of-order transitions are rejected. Reports never use a manually edited summary table.

Overview metrics are cumulative: **collected includes disposed**, pending means generated minus collected, and awaiting disposal means collected minus disposed. Reports instead sum each event in the selected calendar period. A period can collect more than it generates if it clears older waste. Dates are interpreted in **Asia/Kolkata** and converted to aware boundaries, avoiding a dependence on MySQL timezone lookup tables for filtering.

Waste classifications and disposal methods are not a regulatory rules engine. Treatment fields document the operator's supplied record. Demo records and facility names are fictional.

## Tests and validation

Run the regression suite without touching your MySQL data:

```bat
set DB_ENGINE=sqlite
.venv\Scripts\python.exe manage.py check
.venv\Scripts\python.exe manage.py test --verbosity 2
set DB_ENGINE=
```

The suite uses a temporary test database and covers the full HTTP workflow, role routing, cross-hospital and cross-department access, unauthorized writes, bin capacity/weights, special collection validation, duplicate requests/collections/disposals, bin confirmation, issues/resolutions, daily/monthly event-based totals, report scope, CSV formula escaping, login throttling and CSRF.

See `VALIDATION.md` for the actual results and environment limitations. MySQL configuration and driver are included, but a live MySQL server was unavailable on the build computer. The executed tests used SQLite; no claim of a live MySQL integration test is made.

To run against MySQL, create a separate local test account with privileges on both `biotrack` and `test_biotrack`, configure it in `.env`, and run the same test command with `DB_ENGINE=mysql`. Django creates and drops `test_biotrack`; do not point tests at an unrelated existing test database. For example, as root:

```sql
CREATE USER 'biotrack_test'@'localhost' IDENTIFIED BY 'ChooseAnotherTestPassword!';
GRANT ALL PRIVILEGES ON biotrack.* TO 'biotrack_test'@'localhost';
GRANT ALL PRIVILEGES ON test_biotrack.* TO 'biotrack_test'@'localhost';
```

## Troubleshooting

- **`py` not recognized:** install Python 3.12 with the launcher, then reopen Command Prompt.
- **mysqlclient build fails:** use 64-bit CPython 3.12, which has a prebuilt Windows wheel for the locked version. Avoid a different interpreter architecture.
- **Access denied for MySQL:** check the `.env` username/password, database grant, and server port. Do not use root as the application user.
- **Can't connect to MySQL:** start the MySQL Windows service and verify `DB_HOST` / `DB_PORT`.
- **No such table:** run `manage.py migrate` using the same database configuration as the server.
- **Port 8000 busy:** run `manage.py runserver 127.0.0.1:8001` and use http://127.0.0.1:8001/.
- **Can't log in after changing DB mode:** migrate and seed the newly selected database; each database has its own users.
- **Bin is full:** collect its pending entries or create another bin; records cannot exceed capacity.
- **Blank report:** check date and scope. Use Monthly and a date in the seeded month to see the full demo history.

## Project layout

```text
biotrack/
  manage.py
  config/                   Django settings, routes, WSGI
  tracker/
    models.py               Database entities and constraints
    forms.py                Input validation and scoped choices
    services.py             Atomic workflow and permission checks
    views.py                Dashboards, forms, reports, authentication
    urls.py                 Application routes
    tests.py                Workflow and access regression tests
    migrations/             Committed schema migration
    management/commands/    Idempotent fictional demo seed
  templates/                Role-aware pages
  static/                   CSS, JavaScript, favicon
  .env.example              MySQL configuration template
  requirements*.txt         Compatible ranges and tested lock
  start.bat                 Start an installed/configured project
  start-demo.bat            Bootstrap and run an SQLite demo
```

## Local demo versus production

This deliverable is a runnable academic/demo application. `runserver` and the shared demo credentials are intended for localhost. Before real deployment, use unique account passwords, a random secret, `DEBUG=False`, approved host names, HTTPS, database backups, and production static-file serving. The supplied Waitress package can serve the WSGI application behind an HTTPS reverse proxy; it does not serve static files by itself. Login throttling currently uses Django's process-local cache; shared multi-process deployments need a shared cache and edge rate limiting. Test concurrent writes against the intended MySQL deployment before operational use. No live patient data is needed by this project.

Django documentation: https://docs.djangoproject.com/en/5.2/ and MySQL backend configuration: https://docs.djangoproject.com/en/5.2/ref/databases/#mysql-notes.
