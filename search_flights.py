import argparse
import sqlite3
from contextlib import closing
from pathlib import Path
from datetime import date

DB_PATH = Path(__file__).resolve().parent / "data" / "flights.sqlite"

SEARCH_SQL = """
SELECT number, origin, destination, departure_utc, seats_available, fare_cents
FROM flights
WHERE origin = :origin
  AND destination = :destination
  AND seats_available >= :passengers
  AND (:departure_date IS NULL OR date(departure_utc) = :departure_date)
  AND sales_status = 'OPEN'
ORDER BY departure_utc, number
"""


def search_flights(origin, destination, departure_date=None, passengers=1):
    if passengers < 1:
        raise ValueError("passengers must be at least 1")

    parameters = {
        "origin": origin.strip().upper(),
        "destination": destination.strip().upper(),
        "departure_date": departure_date.isoformat() if departure_date else None,
        "passengers": passengers,
    }

    with closing(sqlite3.connect(DB_PATH)) as connection:
        connection.row_factory = sqlite3.Row
        return connection.execute(SEARCH_SQL, parameters).fetchall()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Search Skyline flights by route.")
    parser.add_argument("origin", help="Departure airport code")
    parser.add_argument("destination", help="Arrival airport code")
    parser.add_argument("--date", type=date.fromisoformat, help="UTC date (YYYY-MM-DD)")
    parser.add_argument("--passengers", type=int, default=1, help="Number of passengers")
    args = parser.parse_args()

    try:
        flights = search_flights(args.origin, args.destination, args.date, args.passengers)
    except ValueError as error:
        parser.error(str(error))

    if not flights:
        print("No flights found for this route.")

    for flight in flights:
        print(
            f"{flight['number']} | {flight['origin']} -> {flight['destination']}"
            f" | Departure: {flight['departure_utc']}"
            f" | Seats available: {flight['seats_available']}"
            f" | Fare: {flight['fare_cents']} cents"
        )