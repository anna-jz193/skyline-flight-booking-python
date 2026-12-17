import sqlite3
from contextlib import closing
from pathlib import Path

project_dir = Path(__file__).resolve().parent
db_path = project_dir / "data" / "flights.sqlite"
schema_path = project_dir / "schema.sql"

with closing(sqlite3.connect(db_path)) as connection:
    connection.executescript(schema_path.read_text(encoding="utf-8"))
    count = connection.execute("SELECT COUNT(*) FROM flights").fetchone()[0]

print(f"Database ready: {db_path.name}")
print(f"Flights in database: {count}")