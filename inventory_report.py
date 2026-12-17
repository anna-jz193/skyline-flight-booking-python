import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "data" / "flights.sqlite"

REPORT_SQL = """
WITH confirmed_seats AS (
    SELECT flight_id, SUM(passengers) AS confirmed_passengers
    FROM bookings
    WHERE status = 'CONFIRMED'
    GROUP BY flight_id
)
SELECT f.number, f.origin, f.destination, f.departure_utc, f.sales_status,
       f.capacity, f.seats_available,
       f.capacity - f.seats_available AS reserved_seats,
       COALESCE(c.confirmed_passengers, 0) AS confirmed_passengers
FROM flights AS f
LEFT JOIN confirmed_seats AS c ON c.flight_id = f.id
ORDER BY f.departure_utc, f.number
"""

if __name__ == "__main__":
    with closing(sqlite3.connect(DB_PATH)) as connection:
        connection.row_factory = sqlite3.Row
        flights = connection.execute(REPORT_SQL).fetchall()

    if not flights:
        raise SystemExit("No flights to reconcile. Run python3 load_db.py first.")

    mismatches = 0

    for flight in flights:
        reserved = flight["reserved_seats"]
        confirmed = flight["confirmed_passengers"]
        status = "OK"

        if reserved != confirmed:
            status = "MISMATCH"
            mismatches += 1

        print(
            f"{flight['number']} | {flight['origin']} -> {flight['destination']}"
            f" | {flight['departure_utc']} | {flight['sales_status']}"
            f" | Available: {flight['seats_available']}/{flight['capacity']}"
            f" | Reserved: {reserved} | Confirmed passengers: {confirmed}"
            f" | {status}"
        )

    print(f"Inventory mismatches: {mismatches}")
    if mismatches:
        raise SystemExit(1)