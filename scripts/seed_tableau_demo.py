import sqlite3
from pathlib import Path
import csv
import random
from datetime import date, timedelta

ROOT = Path(__file__).resolve().parents[1]
START_DATE = date(2027, 6, 1)
NUM_DAYS = 28

DAYS = tuple(
    (START_DATE + timedelta(days=offset)).isoformat()
    for offset in range(NUM_DAYS)
)

ROUTES = (
    ("SK101", "LAX", "JFK", "15:00", "20:30", 160, 24900),
    ("SK201", "SFO", "SEA", "17:00", "19:10", 148, 13900),
)

with sqlite3.connect(":memory:") as db:
    db.executescript((ROOT / "schema.sql").read_text())

    for day in DAYS:
        for number, origin, destination, departure, arrival, capacity, fare in ROUTES:
            db.execute(
                """
                INSERT INTO flights (
                    number, origin, destination, departure_utc, arrival_utc,
                    capacity, seats_available, fare_cents
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    number, origin, destination,
                    f"{day}T{departure}:00Z", f"{day}T{arrival}:00Z",
                    capacity, capacity, fare,
                ),
            )

    rng = random.Random(20270601)

    flights_to_seed = db.execute(
        "SELECT id, origin, capacity, fare_cents FROM flights ORDER BY id"
    ).fetchall()

    for flight_id, origin, capacity, fare in flights_to_seed:
        seats_left = round(capacity * rng.uniform(0.65, 0.90))
        cancel_probability = 0.06 if origin == "LAX" else 0.10
        confirmed = 0
        booking_number = 0

        while seats_left > 0:
            passengers = min(rng.randint(1, 3), seats_left)
            seats_left -= passengers
            booking_number += 1
            reference = f"demo-{flight_id}-{booking_number}"
            status = (
                "CANCELLED" if rng.random() < cancel_probability else "CONFIRMED"
            )

            db.execute(
                """
                INSERT INTO bookings (
                    reference, flight_id, passenger_email,
                    passengers, total_cents, status
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    reference, flight_id, f"{reference}@example.invalid",
                    passengers, passengers * fare, status,
                ),
            )

            if status == "CONFIRMED":
                confirmed += passengers

        db.execute(
            "UPDATE flights SET seats_available = capacity - ? WHERE id = ?",
            (confirmed, flight_id),
        )


    report = db.execute((ROOT / "route_metrics.sql").read_text())
    headers = [column[0] for column in report.description]

    output = ROOT / "reports" / "tableau_demo" / "daily_route_metrics.csv"
    output.parent.mkdir(parents=True, exist_ok=True)

    with output.open("w", encoding="utf-8", newline="") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(headers)
        writer.writerows(report)

    print(f"Exported: {output.relative_to(ROOT)}")
    

    flights, seats = db.execute(
        "SELECT COUNT(*), SUM(capacity) FROM flights"
    ).fetchone()
    print(f"Scheduled flights: {flights}")
    print(f"Scheduled seats: {seats}")