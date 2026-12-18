"""Run separately with SKYLINE_RUN_SCALE_TEST=1 python -m unittest tests.test_scale -v."""

import csv
import os
import sqlite3
import unittest
from contextlib import closing
from datetime import date, timedelta
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

from fastapi.testclient import TestClient

import api
import book_flight
import cancel_booking
import flight_sales
import search_flights
from load_db import import_flights
from tests.pipeline_fixture import prepare_test_project, run_script

FLIGHT_ROWS = 8_900_000
AIRPORTS = """
LAX JFK SFO SEA ORD DFW DEN ATL BOS IAD PHX LAS MIA MCO MSP DTW CLT SLC
SAN PDX AUS IAH BNA DCA EWR BWI FLL TPA RDU PIT STL MCI SJC OAK SMF HNL
""".split()

FIRST_FLIGHT = "SK00001"
FIRST_DEPARTURE = "2027-06-01T00:00:00Z"
SAMPLE_EMAIL = "scale@example.com"
OPS_HEADERS = {"X-Ops-Key": "scale-test-key"}


def generate_flights(output):
    schedule = []
    for origin, destination in permutations(AIRPORTS, 2):
        for hour in range(0, 24, 3):
            schedule.append((
                f"SK{len(schedule) + 1:05d}", origin, destination,
                f"T{hour:02d}:00:00Z", f"T{hour + 2:02d}:30:00Z",
                12 + 6 * (hour // 3), 24900 + 900 * (hour // 3),
            ))

    remaining = FLIGHT_ROWS
    day = date(2027, 6, 1)
    with output.open("w", encoding="utf-8", newline="", buffering=1024 * 1024) as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow((
            "number", "origin", "destination", "departure_utc", "arrival_utc",
            "capacity", "fare_cents",
        ))
        while remaining:
            daily_count = min(remaining, len(schedule))
            prefix = day.isoformat()
            writer.writerows(
                (number, origin, destination, prefix + departure, prefix + arrival, capacity, fare)
                for number, origin, destination, departure, arrival, capacity, fare
                in schedule[:daily_count]
            )
            remaining -= daily_count
            day += timedelta(days=1)


@unittest.skipUnless(os.environ.get("SKYLINE_RUN_SCALE_TEST") == "1",
                     "Enable the 8,900,000-row scale test with SKYLINE_RUN_SCALE_TEST=1.")
class FlightScaleTests(unittest.TestCase):
    def test_8900000_flights(self):
        with TemporaryDirectory() as directory:
            test_dir = Path(directory)
            db_path = prepare_test_project(test_dir)
            csv_path = test_dir / "data" / "flights.csv"
            generate_flights(csv_path)
            run_script(test_dir, "init_db.py")

            started = perf_counter()
            self.assertEqual(import_flights(csv_path, db_path), (FLIGHT_ROWS, FLIGHT_ROWS, FLIGHT_ROWS))
            print(f"Initial import: {perf_counter() - started:.2f}s")

            with patch.object(book_flight, "DB_PATH", db_path), patch.object(cancel_booking, "DB_PATH", db_path):
                book_flight.book_flight(FIRST_FLIGHT, FIRST_DEPARTURE, 2, SAMPLE_EMAIL)
                book_flight.book_flight(FIRST_FLIGHT, FIRST_DEPARTURE, 3, SAMPLE_EMAIL)
                reference = book_flight.book_flight(FIRST_FLIGHT, FIRST_DEPARTURE, 1, SAMPLE_EMAIL)
                self.assertTrue(cancel_booking.cancel_booking(reference, SAMPLE_EMAIL))
                self.assertFalse(cancel_booking.cancel_booking(reference, SAMPLE_EMAIL))

            started = perf_counter()
            self.assertEqual(import_flights(csv_path, db_path), (FLIGHT_ROWS, 0, FLIGHT_ROWS))
            print(f"Repeat import: {perf_counter() - started:.2f}s")

            with patch.object(api, "DB_PATH", db_path), patch.object(search_flights, "DB_PATH", db_path), \
                 patch.object(flight_sales, "DB_PATH", db_path), \
                 patch.dict(os.environ, {"SKYLINE_OPS_KEY": OPS_HEADERS["X-Ops-Key"]}), \
                 TestClient(api.app) as client:
                self.check_api(client)

            started = perf_counter()
            output = run_script(test_dir, "export_route_metrics.py")
            self.assertIn("Exported 1112500 route-day rows", output)
            total_flights = 0
            sample_route = None
            with (test_dir / "reports" / "daily_route_metrics.csv").open(
                encoding="utf-8", newline=""
            ) as file:
                for row in csv.DictReader(file):
                    total_flights += int(row["scheduled_flights"])
                    route_key = (row["departure_date_utc"], row["origin"], row["destination"])
                    if route_key == ("2027-06-01", "LAX", "JFK"):
                        sample_route = row

            self.assertEqual(total_flights, FLIGHT_ROWS)
            self.assertIsNotNone(sample_route)
            self.assertEqual(sample_route["scheduled_seats"], "264")
            self.assertEqual(sample_route["confirmed_passengers"], "5")
            self.assertEqual(sample_route["cancelled_bookings"], "1")
            self.assertEqual(sample_route["cancellation_rate"], "0.3333")
            self.assertEqual(sample_route["booked_seat_share"], "0.0189")
            print(f"Report export and verification: {perf_counter() - started:.2f}s")

    def check_api(self, client):
        started = perf_counter()
        response = client.get("/ops/flights", headers=OPS_HEADERS)
        self.assertEqual(response.status_code, 200)
        page = response.json()
        self.assertEqual(len(page["flights"]), 50)
        self.assertLess(len(response.content), 25_000)
        first = page["flights"][0]
        self.assertEqual((first["number"], first["seats_available"], first["confirmed_passengers"]),
                         (FIRST_FLIGHT, 7, 5))
        print(f"First operator page: {(perf_counter() - started) * 1000:.2f} ms, {len(response.content):,} bytes")

        next_page = client.get("/ops/flights", headers=OPS_HEADERS, params={"cursor": page["next_cursor"]})
        self.assertEqual(next_page.status_code, 200)
        later = next_page.json()["flights"]
        self.assertEqual(len(later), 50)
        self.assertGreater(
            (later[0]["departure_utc"], later[0]["number"]),
            (page["flights"][-1]["departure_utc"], page["flights"][-1]["number"]),
        )

        selected = {"number": FIRST_FLIGHT, "departure_utc": FIRST_DEPARTURE}
        started = perf_counter()
        route = {"origin": "LAX", "destination": "JFK", "date": "2027-06-01"}
        response = client.get("/flights", params=route)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 8)
        print(f"Dated route search via API: {(perf_counter() - started) * 1000:.2f} ms")

        for status, expected in (("PAUSED", 7), ("OPEN", 8)):
            response = client.patch("/ops/flights/sales", headers=OPS_HEADERS,
                                    json={**selected, "sales_status": status})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(client.get("/flights", params=route).json()["count"], expected)
            ops = client.get("/ops/flights", headers=OPS_HEADERS, params={"number": FIRST_FLIGHT})
            self.assertEqual(ops.status_code, 200)
            row = ops.json()["flights"][0]
            self.assertEqual((row["sales_status"], row["seats_available"]), (status, 7))
