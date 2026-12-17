import csv
from pathlib import Path

csv_path = Path(__file__).resolve().parent / "data" / "flights.csv"

with csv_path.open(encoding="utf-8", newline="") as file:
    reader = csv.DictReader(file)

    for row in reader:
        number = row["number"].strip().upper()
        origin = row["origin"].strip().upper()
        destination = row["destination"].strip().upper()
        capacity = int(row["capacity"])

        print(f"{number} | {origin} -> {destination} | Seats: {capacity}")
        