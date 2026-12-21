# Skyline Flight Booking

Skyline is a Python flight reservation and operations demo. This implementation uses
synthetic flight data to connect a SQLite booking system, a FastAPI web app,
and a route-level reporting pipeline.

## What you can try

- **Traveler portal** — Search by route, UTC departure date, and party size.
  Book a flight, then look up or cancel the reservation in My Trips.
- **Operations console** — Browse inventory 50 flights at a time, filter by flight number,
  and pause or resume sales. Paused flights remain visible to operators.
- **Data pipeline** — Import validated flight CSVs in batches, reconcile inventory
  against confirmed passenger counts, and export daily route metrics for Tableau.

## Quick start

From the repository root on macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python init_db.py
python load_db.py
python -m uvicorn api:app --reload --host 127.0.0.1
```

| Page | Local URL |
| --- | --- |
| Traveler search and My Trips | http://127.0.0.1:8000/web/ |
| Interactive API docs | http://127.0.0.1:8000/docs |
| Operations console | http://127.0.0.1:8000/web/ops.html |

For a first demo, search **LAX → JFK** on **2027-06-01**. Book two seats
with a sample email such as `alex@example.com`, then use the confirmation
reference and email to find and cancel the booking.

### Enable the operations console

Stop Uvicorn, then run the following in the activated virtual environment:

```bash
export SKYLINE_OPS_KEY="$(python -c 'from secrets import token_urlsafe; print(token_urlsafe(18))')"
printenv SKYLINE_OPS_KEY
python -m uvicorn api:app --reload --host 127.0.0.1
```

Enter the generated key on the local operations page. Pause `SK101`, check
that it disappears from the traveler search, and resume sales to make it
available again. On larger schedules, enter an exact flight number to narrow
the list and use **Next** and **Previous** to browse departures.

The authenticated `GET /ops/flights` endpoint accepts `number`, `limit` (1–100,
default 50), and an optional `cursor`. It returns `flights` and
`next_cursor`. Send the returned cursor back with the same filter to advance.
A null cursor indicates the last page.

## Upgrade an existing demo database

Stop the local server and run `python init_db.py` once after updating the
code. It adds the route search, operations paging, and booking lookup indexes
to the existing database. Index creation can take longer on a large database.

The CSV loader inserts in batches of 10,000 rows within one transaction. A
validation error rolls back the import, and rerunning the same schedule
preserves existing flight inventory and sales status. The import holds a
SQLite write transaction until the file is processed.

## Reporting

```bash
python inventory_report.py
python export_route_metrics.py
```

The inventory report compares reserved seats with confirmed passenger counts
for each flight. Open `reports/daily_route_metrics.csv` in Tableau to analyze
one row per UTC departure date and directional route.

| Metric | Calculation |
| --- | --- |
| Booked seat share | Confirmed passengers divided by scheduled seats |
| Cancellation rate | Cancelled bookings divided by all bookings for flights departing on that route and date. Blank when there are zero bookings. |

The SQL aggregates bookings by flight before rolling up to routes. This
keeps a flight's capacity from being counted once for every booking.


### Tableau dashboard

Open [skyline-route-capacity.twbx](skyline-route-capacity.twbx) in Tableau Public
Desktop and select **Skyline Route Operations**.

The dashboard uses simulated booking and capacity data for LAX → JFK and
SFO → SEA from June 1–28, 2027. It shows scheduled seats and booked seat share
by route, booking cancellation rates, and daily bookings by UTC departure date.
The departure-date filter updates all charts and both KPI cards. The overall
cancellation rate divides total cancelled bookings by total bookings for the
selected dates.

| Departure date filter | Total bookings | Booking cancellation rate |
| --- | ---: | ---: |
| All dates | 3,326 | 7.85% |
| June 8, 2027 | 120 | 7.50% |

#### Regenerate the demo data

From the repository root, run:

```bash
python3 scripts/seed_tableau_demo.py
```

The script writes `reports/daily_route_metrics.csv` with 56 route-day rows,
covering 56 scheduled flights and 8,624 scheduled seats. To use the regenerated
CSV in Tableau, point the workbook's text-file connection to that path.

The demo generator and `export_route_metrics.py` write to the same CSV path.
Run the generator for simulated data or the exporter for metrics from the local
Skyline database.

## Tests

```bash
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

The quick suite uses temporary SQLite databases. It covers transactional
booking and cancellation, operator authorization and pagination, upgrade
compatibility, idempotent imports, rollback on a late invalid row, and route
metrics. The scale test is skipped in this command by default.

### 8.9 million-row scale test

Run the opt-in test from the project root after installing the development dependencies:

```bash
SKYLINE_RUN_SCALE_TEST=1 python -m unittest tests.test_scale -v
```

The test generates exactly **8,900,000 synthetic flight departures** across 36
airports and 1,260 directional routes. It uses a temporary directory with about
570 MiB of input CSV, plus its own SQLite database, indexes, and CSV report.
Allow at least 4 GiB of free space on the temporary filesystem and several
minutes for the two full imports. On systems with a RAM-backed temporary
directory, point `TMPDIR` at a directory on disk if needed.

The test checks the initial import count, a repeat import with zero new rows,
preservation of inventory and idempotent cancellation, two bounded operator
pages, pause and resume behavior, and the exported route metrics. It also
checks that the CSV accounts for all 8,900,000 flights.

#### Measured on the synthetic 8.9 million-flight database

| Check | Before | After |
| --- | --- | --- |
| Operator list request | HTTP 500 after 199.37 s (memory limit) | HTTP 200 for 50 flights, 9,877 bytes, 4.19 ms median |
| Date-filtered route search | 540.79 ms median (table scan) | 1.60 ms median (route index) |
| Repeat CSV import | 66.58 s, 4.88 GiB peak memory | 84.35 s, 54 MiB peak memory, zero rows inserted |

The operator comparison measures the original full response against the first
page of the revised endpoint. Query medians are from five sequential calls
in a local Linux test environment. The import change prioritizes bounded
memory and preserves transactional rollback on bad input.
