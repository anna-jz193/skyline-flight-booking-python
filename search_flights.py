import argparse
import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "data" / "flights.sqlite"

SEARCH_SQL = """
SELECT number, origin, destination, departure_utc, seats_available, fare_cents
FROM flights
WHERE origin = ? AND destination = ?
ORDER BY departure_utc, number
"""


def search_flights(origin, destination):
    route = (origin.strip().upper(), destination.strip().upper())

    with closing(sqlite3.connect(DB_PATH)) as connection:
        connection.row_factory = sqlite3.Row
        return connection.execute(SEARCH_SQL, route).fetchall()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Search Skyline flights by route.")
    parser.add_argument("origin", help="Departure airport code")
    parser.add_argument("destination", help="Arrival airport code")
    args = parser.parse_args()

    flights = search_flights(args.origin, args.destination)

    if not flights:
        print("No flights found for this route.")

    for flight in flights:
        print(
            f"{flight['number']} | {flight['origin']} -> {flight['destination']}"
            f" | Departure: {flight['departure_utc']}"
            f" | Seats available: {flight['seats_available']}"
            f" | Fare: {flight['fare_cents']} cents"
        )