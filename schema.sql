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

CREATE TABLE IF NOT EXISTS bookings (
    reference TEXT PRIMARY KEY NOT NULL,
    flight_id INTEGER NOT NULL REFERENCES flights(id),
    passenger_email TEXT NOT NULL,
    passengers INTEGER NOT NULL CHECK (passengers > 0),
    total_cents INTEGER NOT NULL CHECK (total_cents > 0),
    status TEXT NOT NULL DEFAULT 'CONFIRMED'
        CHECK (status IN ('CONFIRMED', 'CANCELLED')),
    created_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE INDEX IF NOT EXISTS flights_departure_number_idx
    ON flights(departure_utc, number);

CREATE INDEX IF NOT EXISTS flights_route_departure_idx
    ON flights(origin, destination, departure_utc);

CREATE INDEX IF NOT EXISTS bookings_flight_status_idx
    ON bookings(flight_id, status);
