import csv
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

PROJECT_DIR = Path(__file__).resolve().parent
DB_PATH = PROJECT_DIR / "data" / "flights.sqlite"
SQL_PATH = PROJECT_DIR / "route_metrics.sql"
OUTPUT_PATH = PROJECT_DIR / "reports" / "daily_route_metrics.csv"

if __name__ == "__main__":
    with closing(sqlite3.connect(DB_PATH)) as connection:
        cursor = connection.execute(SQL_PATH.read_text(encoding="utf-8"))
        headers = [column[0] for column in cursor.description]
        rows = cursor.fetchall()

    OUTPUT_PATH.parent.mkdir(exist_ok=True)

    with TemporaryDirectory(dir=OUTPUT_PATH.parent) as directory:
        temporary_path = Path(directory) / OUTPUT_PATH.name

        with temporary_path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(headers)
            writer.writerows(rows)

        temporary_path.replace(OUTPUT_PATH)

    print(f"Exported {len(rows)} route-day rows to {OUTPUT_PATH.relative_to(PROJECT_DIR)}")