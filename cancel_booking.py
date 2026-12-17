import argparse
import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "data" / "flights.sqlite"


def cancel_booking(reference, email):
    parameters = {
        "reference": reference.strip().lower(),
        "email": email.strip().lower(),
    }

    with closing(sqlite3.connect(DB_PATH)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        with connection:
            result = connection.execute("""
                UPDATE bookings
                SET status = 'CANCELLED'
                WHERE reference = :reference AND passenger_email = :email
                  AND status = 'CONFIRMED'
                """, parameters)

            booking = connection.execute("""
                SELECT flight_id, passengers
                FROM bookings
                WHERE reference = :reference AND passenger_email = :email
                """, parameters).fetchone()

            if booking is None:
                raise ValueError("No booking found for that reference and email.")

            if result.rowcount == 0:
                return False

            flight_id, passengers = booking
            connection.execute("""
                UPDATE flights
                SET seats_available = seats_available + ?
                WHERE id = ?
                """, (passengers, flight_id))

    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Cancel a Skyline booking.")
    parser.add_argument("reference")
    parser.add_argument("email")
    args = parser.parse_args()

    try:
        cancelled = cancel_booking(args.reference, args.email)
    except ValueError as error:
        parser.exit(1, f"{error}\n")

    if cancelled:
        print("Booking cancelled. Seats restored.")
    else:
        print("Booking was already cancelled.")