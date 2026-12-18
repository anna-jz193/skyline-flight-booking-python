WITH daily_route_metrics (
    departure_date_utc, origin, destination,
    scheduled_seats, confirmed_passengers
) AS (
    VALUES
        ('2027-06-01', 'LAX', 'JFK', 10, 9),
        ('2027-06-04', 'LAX', 'JFK', 30, 15),
        ('2027-06-08', 'LAX', 'JFK', 10, 3),
        ('2027-06-11', 'LAX', 'JFK', 30, 9),
        ('2027-06-01', 'SFO', 'SEA', 20, 12),
        ('2027-06-08', 'SFO', 'SEA', 20, 10)
),
route_days AS (
    SELECT
        date(departure_date_utc, 'weekday 0', '-6 days') AS week_start_utc,
        origin,
        destination,
        scheduled_seats,
        confirmed_passengers
    FROM daily_route_metrics
),
weekly AS (
    SELECT
        week_start_utc,
        origin,
        destination,
        SUM(scheduled_seats) AS total_scheduled_seats,
        SUM(confirmed_passengers) AS total_confirmed_passengers,
        1.0 * SUM(confirmed_passengers)
            / NULLIF(SUM(scheduled_seats), 0) AS weekly_booked_seat_share
    FROM route_days
    GROUP BY week_start_utc, origin, destination
),
weekly_comparison AS (
    SELECT
        weekly.*,
        LAG(week_start_utc) OVER route_history AS previous_week_start_utc,
        LAG(weekly_booked_seat_share) OVER route_history AS previous_week_share
    FROM weekly
    WINDOW route_history AS (
        PARTITION BY origin, destination
        ORDER BY week_start_utc
    )
),
weekly_changes AS (
    SELECT
        week_start_utc,
        origin,
        destination,
        weekly_booked_seat_share,
        previous_week_share,
        ROUND(100.0 * (weekly_booked_seat_share - previous_week_share), 6)
            AS change_percentage_points
    FROM weekly_comparison
    WHERE previous_week_start_utc = date(week_start_utc, '-7 days')
),
ranked_declines AS (
    SELECT
        weekly_changes.*,
        RANK() OVER (
            PARTITION BY week_start_utc
            ORDER BY change_percentage_points ASC
        ) AS decline_rank
    FROM weekly_changes
    WHERE change_percentage_points < 0
)
SELECT
    week_start_utc,
    origin,
    destination,
    ROUND(100.0 * previous_week_share, 1) AS previous_week_pct,
    ROUND(100.0 * weekly_booked_seat_share, 1) AS booked_seat_pct,
    change_percentage_points,
    decline_rank
FROM ranked_declines
WHERE decline_rank = 1
ORDER BY week_start_utc, origin, destination;