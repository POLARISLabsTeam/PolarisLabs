# BioTrack validation

Validated on Windows with Python 3.12, Django 5.2.17, and SQLite, on 24-25 September 2026.

## Automated checks

- 29 tests passed in the complete Django test suite.
- Django system check: no issues.
- Migration drift check (`makemigrations --check --dry-run`): no changes detected.
- Fresh demo seed creates 3 hospitals, 6 departments, 24 bins, 168 entries and exactly 4 categories; repeating it does not duplicate data or reset passwords.
- All three seeded role credentials authenticate and route to the correct dashboard.
- The complete HTTP workflow records entry, request, assignment, start, collection and disposal; report totals and bin load are verified.
- Negative tests cover other hospitals and departments, other workers' tasks, unauthorized role routes/actions, forged bin/entry selections, nonpositive/excess weights, duplicate and out-of-order operations, incorrect bin confirmation and missing special instructions.
- Reports are checked for daily/monthly event dates, isolation, default CSV export, invalid dates and spreadsheet formula escaping.
- Issue reporting/resolution, CSRF enforcement, login throttling and all role-specific page renders are covered.

## Browser verification

- Signed in as supervisor, hospital staff and sanitation staff.
- Checked supervisor dashboard at 1440 x 1000 and mobile layout at 390 x 844.
- Verified the mobile navigation button expands and the dashboard has no page-level horizontal overflow; wide history tables have their own scroll containers.
- Entered a fictional 1.25 kg waste batch through the mobile form and requested collection.
- Assigned the request as supervisor, started and collected it as sanitation staff using the correct bin code, then recorded disposal as supervisor.
- Verified the task showed Disposed and the daily report showed generated, collected and disposed totals of 1.25 kg for the new batch.
- Inspected category breakdown, seven-day chart, accessible chart values control, inventory and QR label routes.

## Limits of verification

A live MySQL service was unavailable. The MySQL driver is installed and the project includes native Django MySQL configuration, migrations, SQL setup instructions and an optional MySQL test procedure. Tests were executed against SQLite, not MySQL. MySQL-specific lock/concurrency behavior remains unverified against a live server.

Print-to-PDF uses the browser print dialog; server-side PDF generation and camera-based QR scanning are not implemented. The interface provides CSV export, print styles, downloadable QR labels and typed/scanner-entered bin confirmation.

The local browser preview contains the extra fictional workflow-verification record. The distributed archive excludes the runtime database and creates a clean demo through seed_demo.
