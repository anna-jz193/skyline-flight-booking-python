# Skyline Flight Booking

Skyline is a Python flight reservation and operations demo. This implementation uses
synthetic flight data to connect a SQLite booking system, a FastAPI web app,
and a route-level reporting pipeline.

## What you can try

- **Traveler portal** — Search by route, UTC departure date, and party size.
  Book a flight, then look up or cancel the reservation in My Trips.
- **Operations console** — View seat inventory and pause or resume sales.
  Paused flights remain visible to operators while new reservations are blocked.
- **Data pipeline** — Validate and import a flight CSV, reconcile inventory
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
available again.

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

## Tests

```bash
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

The four tests use temporary SQLite databases. They cover transactional
booking and repeat cancellation, operator authorization and sales controls,
repeat imports that preserve inventory, and route metric calculations.