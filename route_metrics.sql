WITH bookings_by_flight AS (
    SELECT flight_id,
           COUNT(*) AS total_bookings,
           SUM(CASE WHEN status = 'CONFIRMED' THEN passengers ELSE 0 END)
               AS confirmed_passengers,
           SUM(CASE WHEN status = 'CANCELLED' THEN 1 ELSE 0 END)
               AS cancelled_bookings
    FROM bookings
    GROUP BY flight_id
),
daily_routes AS (
    SELECT date(f.departure_utc) AS departure_date_utc,
           f.origin,
           f.destination,
           COUNT(*) AS scheduled_flights,
           SUM(f.capacity) AS scheduled_seats,
           SUM(COALESCE(b.confirmed_passengers, 0)) AS confirmed_passengers,
           SUM(COALESCE(b.total_bookings, 0)) AS total_bookings,
           SUM(COALESCE(b.cancelled_bookings, 0)) AS cancelled_bookings
    FROM flights AS f
    LEFT JOIN bookings_by_flight AS b ON b.flight_id = f.id
    GROUP BY date(f.departure_utc), f.origin, f.destination
)
SELECT daily_routes.*,
       ROUND(1.0 * confirmed_passengers / NULLIF(scheduled_seats, 0), 4)
           AS booked_seat_share,
       ROUND(1.0 * cancelled_bookings / NULLIF(total_bookings, 0), 4)
           AS cancellation_rate
FROM daily_routes
ORDER BY departure_date_utc, origin, destination;