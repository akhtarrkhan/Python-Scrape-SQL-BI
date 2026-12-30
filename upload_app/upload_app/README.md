# Incident upload

Upload a CSV, have Python check it, load the good rows into Postgres, then refresh Power BI.

    Browser (HTML/CSS/JS) -> FastAPI (main.py) -> validation.py -> Postgres (database.py) -> Power BI

## Set up once

Open a terminal in this folder:

    py -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    copy .env.example .env

Open `.env` and replace `your_password_here` with your Postgres password. The app uses the
`recruitment_fraud` database and creates its own tables. It doesn't touch your existing ones.

## Run

    .venv\Scripts\python -m uvicorn main:app

Open http://localhost:8000. Press Ctrl+C in the terminal to stop.
If it stops at start-up with a connection error, check that Postgres is running and the password in `.env` is right.

## Connect Power BI (once)

1. Load `cleanedfinaldata.csv` through the page first, so the database has data.
2. Save a copy of the .pbix.
3. In Power BI: Transform data > select `cleanedfinaldata` > Advanced Editor.
4. Replace everything with the contents of `power_query.txt`, then Done.
5. When asked for credentials, choose Database and enter your Postgres username and password.
   If it warns about an unencrypted connection, that's expected for a database on your own PC.
6. Close & Apply. You should see the same totals as before: 202 entities and 228 grievances.

After that: upload, click Load, then Home > Refresh.

## What gets rejected

Missing values, grievance counts that aren't whole numbers from 1 to 1000, invalid or future dates,
pincodes that aren't 6 digits, invalid IP addresses, unknown fraud types or statuses, an incident ID
repeated in the file, and an incident ID that already belongs to a different entity.

A pincode that doesn't match its city is loaded with a warning. Rejected rows and their reasons are
kept in the `rejected_rows` table.

## Tests

    .venv\Scripts\python -m pytest
