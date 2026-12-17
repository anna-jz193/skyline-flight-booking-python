import sqlite3
from contextlib import closing
from pathlib import Path

from ingest import load_flights

project_dir = Path(__file__).resolve().parent
csv_path = project_dir / "data" / "flights.csv"
db_path = project_dir / "data" / "flights.sqlite"

insert_flight = """
INSERT INTO flights (
    number, origin, destination, departure_utc, arrival_utc,
    capacity, seats_available, fare_cents
) VALUES (
    :number, :origin, :destination, :departure_utc, :arrival_utc,
    :capacity, :capacity, :fare_cents
)
ON CONFLICT(number, departure_utc) DO NOTHING
"""

try:
    flights = load_flights(csv_path)
except ValueError as error:
    raise SystemExit(str(error)) from None

with closing(sqlite3.connect(db_path)) as connection:
    with connection:
        result = connection.executemany(insert_flight, flights)
        total = connection.execute("SELECT COUNT(*) FROM flights").fetchone()[0]

print(f"Rows read: {len(flights)}")
print(f"Flights inserted: {result.rowcount}")
print(f"Flights in database: {total}")