import sqlite3
from contextlib import closing
from itertools import islice
from pathlib import Path

from ingest import iter_flights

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


BATCH_SIZE = 10_000


def import_flights(source, database):
    read = inserted = 0
    with closing(sqlite3.connect(database, timeout=30)) as connection:
        connection.execute("PRAGMA cache_size = -32768")
        with connection, closing(iter_flights(source)) as flights:
            connection.execute("BEGIN IMMEDIATE")
            while batch := list(islice(flights, BATCH_SIZE)):
                result = connection.executemany(insert_flight, batch)
                read += len(batch)
                inserted += result.rowcount
            total = connection.execute("SELECT COUNT(*) FROM flights").fetchone()[0]
    return read, inserted, total


if __name__ == "__main__":
    try:
        read, inserted, total = import_flights(csv_path, db_path)
    except ValueError as error:
        raise SystemExit(str(error)) from None

    print(f"Rows read: {read}")
    print(f"Flights inserted: {inserted}")
    print(f"Flights in database: {total}")
