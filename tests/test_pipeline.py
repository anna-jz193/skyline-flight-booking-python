import csv
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import book_flight
import cancel_booking
import load_db
from tests.pipeline_fixture import build_test_database, run_script

NUMBER = "SK101"
DEPARTURE = "2027-06-01T15:15:00Z"
EMAIL = "alex@example.com"


class PipelineTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.test_dir = Path(directory.name)
        self.db_path = build_test_database(self.test_dir)

    def book(self, passengers):
        with patch.object(book_flight, "DB_PATH", self.db_path):
            return book_flight.book_flight(NUMBER, DEPARTURE, passengers, EMAIL)

    def test_reimport_keeps_existing_inventory(self):
        self.book(2)
        output = run_script(self.test_dir, "load_db.py")
        self.assertIn("Flights inserted: 0", output)

        with closing(sqlite3.connect(self.db_path)) as connection:
            count = connection.execute("SELECT COUNT(*) FROM flights").fetchone()[0]
            available = connection.execute(
                "SELECT seats_available FROM flights WHERE number = ? AND departure_utc = ?",
                (NUMBER, DEPARTURE),
            ).fetchone()[0]

        self.assertEqual(count, 2)
        self.assertEqual(available, 10)

    def test_route_export_counts_capacity_once_per_flight(self):
        self.book(2)
        self.book(3)
        cancelled_reference = self.book(1)

        with patch.object(cancel_booking, "DB_PATH", self.db_path):
            self.assertTrue(cancel_booking.cancel_booking(cancelled_reference, EMAIL))

        run_script(self.test_dir, "export_route_metrics.py")
        csv_path = self.test_dir / "reports" / "daily_route_metrics.csv"

        with csv_path.open(encoding="utf-8", newline="") as file:
            routes = {
                (row["departure_date_utc"], row["origin"], row["destination"]): row
                for row in csv.DictReader(file)
            }

        lax = routes[("2027-06-01", "LAX", "JFK")]
        self.assertEqual(lax["scheduled_flights"], "1")
        self.assertEqual(lax["scheduled_seats"], "12")
        self.assertEqual(lax["confirmed_passengers"], "5")
        self.assertEqual(lax["total_bookings"], "3")
        self.assertEqual(lax["cancelled_bookings"], "1")
        self.assertAlmostEqual(float(lax["booked_seat_share"]), 5 / 12, places=4)
        self.assertAlmostEqual(float(lax["cancellation_rate"]), 1 / 3, places=4)

        sfo = routes[("2027-06-01", "SFO", "SEA")]
        self.assertEqual(sfo["cancellation_rate"], "")

    def test_invalid_late_csv_row_rolls_back_previous_batch(self):
        csv_path = self.test_dir / "data" / "flights.csv"
        with csv_path.open(encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            fields = reader.fieldnames
            flight = next(reader)

        with csv_path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            writer.writerow({**flight, "number": "SK-VALID"})
            writer.writerow({**flight, "number": "SK-INVALID", "fare_cents": "free"})

        with patch.object(load_db, "BATCH_SIZE", 1):
            with self.assertRaisesRegex(ValueError, "Line 3: fare_cents must be an integer"):
                load_db.import_flights(csv_path, self.db_path)

        with closing(sqlite3.connect(self.db_path)) as connection:
            rows = connection.execute("SELECT number FROM flights ORDER BY number").fetchall()
        self.assertEqual(rows, [("SK101",), ("SK210",)])

    def test_reinitializing_adds_indexes_to_existing_database(self):
        self.book(2)
        with closing(sqlite3.connect(self.db_path)) as connection, connection:
            connection.execute("DROP INDEX flights_departure_number_idx")
            connection.execute("DROP INDEX flights_route_departure_idx")
            connection.execute("DROP INDEX bookings_flight_status_idx")

        run_script(self.test_dir, "init_db.py")

        with closing(sqlite3.connect(self.db_path)) as connection:
            indexes = {
                row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='index'")
            }
            self.assertTrue({
                "flights_departure_number_idx", "flights_route_departure_idx",
                "bookings_flight_status_idx",
            } <= indexes)
            self.assertEqual(connection.execute(
                "SELECT seats_available FROM flights WHERE number = ?", (NUMBER,)
            ).fetchone()[0], 10)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM bookings").fetchone()[0], 1)
