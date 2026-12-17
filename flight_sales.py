import argparse
import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "data" / "flights.sqlite"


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