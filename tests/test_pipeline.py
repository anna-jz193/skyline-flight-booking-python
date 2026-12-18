import csv
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import book_flight
import cancel_booking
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