import argparse
import base64
import json
import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "data" / "flights.sqlite"


# Select only one page before looking up confirmed passengers for those flights.
PAGE_SQL = """
WITH page AS (
    SELECT id, number, origin, destination, departure_utc, sales_status,
           capacity, seats_available
    FROM flights
    {where}
    ORDER BY departure_utc, number
    LIMIT :probe_limit
)
SELECT f.number, f.origin, f.destination, f.departure_utc, f.sales_status,
       f.capacity, f.seats_available,
       f.capacity - f.seats_available AS reserved_seats,
       COALESCE((
           SELECT SUM(b.passengers)
           FROM bookings AS b
           WHERE b.flight_id = f.id AND b.status = 'CONFIRMED'
       ), 0) AS confirmed_passengers
FROM page AS f
ORDER BY f.departure_utc, f.number
"""


def decode_cursor(cursor):
    try:
        position = json.loads(base64.b64decode(cursor, altchars=b"-_", validate=True))
    except ValueError:
        raise ValueError("Invalid flights cursor.") from None

    if (
        not isinstance(position, list)
        or len(position) != 2
        or not all(isinstance(value, str) for value in position)
    ):
        raise ValueError("Invalid flights cursor.")
    return position


def list_flights_page(db_path, limit, cursor=None, number=None):
    filters = []
    parameters = {"probe_limit": limit + 1}

    if number is not None:
        filters.append("number = :number")
        parameters["number"] = number.strip().upper()

    if cursor is not None:
        departure, last_number = decode_cursor(cursor)
        filters.append("(departure_utc, number) > (:departure, :last_number)")
        parameters.update(departure=departure, last_number=last_number)

    where = "WHERE " + " AND ".join(filters) if filters else ""
    with closing(sqlite3.connect(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(PAGE_SQL.format(where=where), parameters).fetchall()

    flights = [dict(row) for row in rows[:limit]]
    next_cursor = None
    if len(rows) > limit:
        last = flights[-1]
        position = json.dumps([last["departure_utc"], last["number"]]).encode("utf-8")
        next_cursor = base64.urlsafe_b64encode(position).decode("ascii")

    return {"flights": flights, "next_cursor": next_cursor}


def set_sales_status(number, departure, status):
    with closing(sqlite3.connect(DB_PATH)) as connection:
        with connection:
            result = connection.execute("""
                UPDATE flights
                SET sales_status = ?
                WHERE number = ? AND departure_utc = ?
                """, (status, number.strip().upper(), departure))

            if result.rowcount == 0:
                raise ValueError("Flight not found.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Pause or resume flight sales.")
    parser.add_argument("action", choices=("pause", "resume"))
    parser.add_argument("number")
    parser.add_argument("departure", help="UTC departure shown in search results")
    args = parser.parse_args()

    status = {"pause": "PAUSED", "resume": "OPEN"}[args.action]

    try:
        set_sales_status(args.number, args.departure, status)
    except ValueError as error:
        parser.exit(1, f"{error}\n")

    print(f"{args.number.upper()} sales status: {status}")
