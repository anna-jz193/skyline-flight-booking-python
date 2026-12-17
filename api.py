from datetime import date
from typing import Optional

from fastapi import FastAPI, Query

from search_flights import search_flights

app = FastAPI(title="Skyline Flight Booking API")


@app.get("/flights")
def get_flights(
    origin: str,
    destination: str,
    departure_date: Optional[date] = Query(default=None, alias="date"),
    passengers: int = Query(default=1, ge=1),
):
    rows = search_flights(origin, destination, departure_date, passengers)
    flights = [dict(row) for row in rows]

    return {"count": len(flights), "flights": flights}