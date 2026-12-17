import csv
from pathlib import Path

csv_path = Path(__file__).resolve().parent / "data" / "flights.csv"

with csv_path.open(encoding="utf-8", newline="") as file:
    reader = csv.DictReader(file)

    for row in reader:
        line_number = reader.line_num
        number = row["number"].strip().upper()
        origin = row["origin"].strip().upper()
        destination = row["destination"].strip().upper()

        try:
            capacity = int(row["capacity"])
        except (TypeError, ValueError):
            raise SystemExit(
                f"Line {line_number}: capacity must be an integer."
            ) from None

        if capacity <= 0:
            raise SystemExit(
                f"Line {line_number}: capacity must be greater than 0."
            )

        print(f"{number} | {origin} -> {destination} | Seats: {capacity}")