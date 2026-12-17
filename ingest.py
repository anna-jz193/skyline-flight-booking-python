import csv
from pathlib import Path

# validation for capacity and fare_cents fields
def parse_positive_int(value, field, line_number):
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"Line {line_number}: {field} must be an integer.") from None

    if number <= 0:
        raise ValueError(f"Line {line_number}: {field} must be greater than 0.")

    return number


def load_flights(csv_path):
    flights = []

    with csv_path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            line_number = reader.line_num
            flight = {
                "number": row["number"].strip().upper(),
                "origin": row["origin"].strip().upper(),
                "destination": row["destination"].strip().upper(),
                "departure_utc": row["departure_utc"],
                "arrival_utc": row["arrival_utc"],
                "capacity": parse_positive_int(row["capacity"], "capacity", line_number),
                "fare_cents": parse_positive_int(row["fare_cents"], "fare_cents", line_number)
            }
            flights.append(flight)

    return flights


if __name__ == "__main__":
    csv_path = Path(__file__).resolve().parent / "data" / "flights.csv"

    try:
        flights = load_flights(csv_path)
    except ValueError as error:
        raise SystemExit(str(error)) from None

    for flight in flights:
        print(
            f"{flight['number']} | {flight['origin']} -> {flight['destination']}"
            f" | Seats: {flight['capacity']} | Fare: {flight['fare_cents']} cents"
        )