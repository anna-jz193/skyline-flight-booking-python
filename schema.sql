CREATE TABLE IF NOT EXISTS flights (
    id INTEGER PRIMARY KEY,
    number TEXT NOT NULL,
    origin TEXT NOT NULL,
    destination TEXT NOT NULL,
    departure_utc TEXT NOT NULL,
    arrival_utc TEXT NOT NULL,
    capacity INTEGER NOT NULL CHECK (capacity > 0),
    seats_available INTEGER NOT NULL CHECK (
        seats_available BETWEEN 0 AND capacity
    ),
    fare_cents INTEGER NOT NULL CHECK (fare_cents > 0),
    CHECK (origin <> destination),
    UNIQUE (number, departure_utc)
);