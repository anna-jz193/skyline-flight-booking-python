import os
import sqlite3
import unittest
from contextlib import ExitStack, closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient
from tests.pipeline_fixture import build_test_database

import api
import book_flight
import cancel_booking
import flight_sales
import lookup_booking
import search_flights

ROUTE = {"origin": "LAX", "destination": "JFK", "date": "2027-06-01"}
FLIGHT = {"number": "SK101", "departure_utc": "2027-06-01T15:15:00Z"}
BOOKING = {**FLIGHT, "passengers": 2, "email": "alex@example.com"}
OPS_HEADERS = {"X-Ops-Key": "test-only-key"}


class BookingApiTests(unittest.TestCase):
    def setUp(self):
        resources = ExitStack()
        self.addCleanup(resources.close)
        test_dir = Path(resources.enter_context(TemporaryDirectory()))
        db_path = build_test_database(test_dir)
        self.db_path = db_path
        for module in (
            api, book_flight, cancel_booking, flight_sales, lookup_booking, search_flights
        ):
            resources.enter_context(patch.object(module, "DB_PATH", db_path))

        resources.enter_context(
            patch.dict(os.environ, {"SKYLINE_OPS_KEY": "test-only-key"})
        )
        self.client = resources.enter_context(TestClient(api.app))

    def test_booking_and_repeated_cancellation(self):
        created = self.client.post("/bookings", json=BOOKING)
        self.assertEqual(created.status_code, 201)

        access = {"reference": created.json()["reference"], "email": BOOKING["email"]}
        booking = self.client.post("/bookings/lookup", json=access).json()
        self.assertEqual(booking["total_cents"], 49800)

        invalid = self.client.post("/bookings", json={**BOOKING, "passengers": 0})
        oversell = self.client.post("/bookings", json={**BOOKING, "passengers": 11})
        self.assertEqual(invalid.status_code, 422)
        self.assertEqual(oversell.status_code, 409)

        flights = self.client.get("/flights", params=ROUTE).json()["flights"]
        self.assertEqual(flights[0]["seats_available"], 10)

        first = self.client.post("/bookings/cancel", json=access)
        second = self.client.post("/bookings/cancel", json=access)
        self.assertEqual(first.json(), {"status": "CANCELLED", "changed": True})
        self.assertEqual(second.json(), {"status": "CANCELLED", "changed": False})

        flights = self.client.get("/flights", params=ROUTE).json()["flights"]
        self.assertEqual(flights[0]["seats_available"], 12)

    def test_operators_can_pause_and_resume_sales(self):
        path = "/ops/flights/sales"
        pause = {**FLIGHT, "sales_status": "PAUSED"}

        self.assertEqual(self.client.patch(path, json=pause).status_code, 401)
        paused = self.client.patch(path, headers=OPS_HEADERS, json=pause)
        self.assertEqual(paused.status_code, 200)
        self.assertEqual(self.client.get("/flights", params=ROUTE).json()["count"], 0)
        self.assertEqual(self.client.post("/bookings", json=BOOKING).status_code, 409)

        ops = self.client.get("/ops/flights", headers=OPS_HEADERS).json()
        flight = next(row for row in ops["flights"] if row["number"] == "SK101")
        self.assertEqual((flight["sales_status"], flight["seats_available"]), ("PAUSED", 12))

        resume = {**FLIGHT, "sales_status": "OPEN"}
        reopened = self.client.patch(path, headers=OPS_HEADERS, json=resume)
        self.assertEqual(reopened.status_code, 200)
        self.assertEqual(self.client.get("/flights", params=ROUTE).json()["count"], 1)

    def test_operations_cursor_handles_equal_departure_times(self):
        with closing(sqlite3.connect(self.db_path)) as connection, connection:
            connection.execute("""
                INSERT INTO flights (
                    number, origin, destination, departure_utc, arrival_utc,
                    capacity, seats_available, fare_cents
                )
                SELECT 'SK102', origin, destination, departure_utc, arrival_utc,
                       capacity, seats_available, fare_cents
                FROM flights WHERE number = 'SK101'
            """)

        first = self.client.get("/ops/flights", headers=OPS_HEADERS, params={"limit": 1})
        self.assertEqual(first.status_code, 200)
        page = first.json()
        self.assertEqual([row["number"] for row in page["flights"]], ["SK101"])

        second = self.client.get("/ops/flights", headers=OPS_HEADERS, params={
            "limit": 1, "cursor": page["next_cursor"],
        })
        self.assertEqual(second.status_code, 200)
        page = second.json()
        self.assertEqual([row["number"] for row in page["flights"]], ["SK102"])

        third = self.client.get("/ops/flights", headers=OPS_HEADERS, params={
            "limit": 1, "cursor": page["next_cursor"],
        }).json()
        self.assertEqual([row["number"] for row in third["flights"]], ["SK210"])
        self.assertIsNone(third["next_cursor"])

        filtered = self.client.get("/ops/flights", headers=OPS_HEADERS, params={"number": "sk102"})
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual([row["number"] for row in filtered.json()["flights"]], ["SK102"])

    def test_operations_rejects_invalid_paging_parameters(self):
        malformed = self.client.get("/ops/flights", headers=OPS_HEADERS, params={"cursor": "invalid!"})
        too_many = self.client.get("/ops/flights", headers=OPS_HEADERS, params={"limit": 101})
        self.assertEqual(malformed.status_code, 400)
        self.assertEqual(too_many.status_code, 422)
