import argparse
import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "data" / "flights.sqlite"

LOOKUP_SQL = """
SELECT f.number, f.origin, f.destination, f.departure_utc,
       b.passengers, b.total_cents, b.status
FROM bookings AS b
JOIN flights AS f ON b.flight_id = f.id
WHERE b.reference = :reference
  AND b.passenger_email = :email
"""


def lookup_booking(reference, email):
    parameters = {
        "reference": reference.strip().lower(),
        "email": email.strip().lower(),
    }

    with closing(sqlite3.connect(DB_PATH)) as connection:
        connection.row_factory = sqlite3.Row
        return connection.execute(LOOKUP_SQL, parameters).fetchone()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Look up a Skyline booking.")
    parser.add_argument("reference", help="Booking confirmation reference")
    parser.add_argument("email", help="Email used when booking")
    args = parser.parse_args()

    booking = lookup_booking(args.reference, args.email)

    if booking is None:
        parser.exit(1, "No booking found for that reference and email.\n")

    print(f"Flight: {booking['number']} | {booking['origin']} -> {booking['destination']}")
    print(f"Departure: {booking['departure_utc']}")
    print(f"Travelers: {booking['passengers']}")
    print(f"Total: {booking['total_cents']} cents")
    print(f"Status: {booking['status']}")