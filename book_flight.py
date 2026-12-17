import argparse
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4

DB_PATH = Path(__file__).resolve().parent / "data" / "flights.sqlite"


def book_flight(number, departure, passengers, email):
    if passengers < 1:
        raise ValueError("passengers must be at least 1")

    reference = uuid4().hex
    parameters = {
        "number": number.strip().upper(),
        "departure": departure,
        "passengers": passengers,
        "email": email.strip().lower(),
        "reference": reference,
    }

    with closing(sqlite3.connect(DB_PATH)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        with connection:
            result = connection.execute("""
                UPDATE flights
                SET seats_available = seats_available - :passengers
                WHERE number = :number AND departure_utc = :departure
                  AND seats_available >= :passengers
                  AND sales_status = 'OPEN'
                """, parameters)

            if result.rowcount != 1:
                raise ValueError("Flight not found, sales paused, or not enough seats.")

            connection.execute("""
                INSERT INTO bookings (
                    reference, flight_id, passenger_email, passengers, total_cents
                )
                SELECT :reference, id, :email, :passengers, :passengers * fare_cents
                FROM flights
                WHERE number = :number AND departure_utc = :departure
                """, parameters)

    return reference


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Book a Skyline flight.")
    parser.add_argument("number")
    parser.add_argument("departure", help="UTC departure shown in search results")
    parser.add_argument("passengers", type=int)
    parser.add_argument("email")
    args = parser.parse_args()

    try:
        reference = book_flight(args.number, args.departure, args.passengers, args.email)
    except ValueError as error:
        parser.error(str(error))

    print(f"Booking confirmed: {reference}")