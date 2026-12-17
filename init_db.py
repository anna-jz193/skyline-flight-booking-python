import sqlite3
from contextlib import closing
from pathlib import Path

project_dir = Path(__file__).resolve().parent
db_path = project_dir / "data" / "flights.sqlite"
schema_path = project_dir / "schema.sql"

with closing(sqlite3.connect(db_path)) as connection:
    connection.executescript(schema_path.read_text(encoding="utf-8"))
    with connection:
        connection.execute("BEGIN IMMEDIATE")
        columns = {
            column[1] for column in connection.execute("PRAGMA table_info(flights)")
        }

        if "sales_status" not in columns:
            connection.execute("""
                ALTER TABLE flights
                ADD COLUMN sales_status TEXT NOT NULL DEFAULT 'OPEN'
                    CHECK (sales_status IN ('OPEN', 'PAUSED'))
            """)
    count = connection.execute("SELECT COUNT(*) FROM flights").fetchone()[0]

print(f"Database ready: {db_path.name}")
print(f"Flights in database: {count}")