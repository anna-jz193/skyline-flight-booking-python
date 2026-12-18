from datetime import date
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from book_flight import book_flight

from search_flights import search_flights

app = FastAPI(title="Skyline Flight Booking API")


# check if the flight is available for booking and return the list of flights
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


# check if the flight is available for booking and return the booking reference
class BookingRequest(BaseModel):
    number: str = Field(min_length=1)
    departure_utc: str = Field(min_length=1)
    passengers: int = Field(ge=1, strict=True)
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@app.post("/bookings", status_code=201)
def create_booking(request: BookingRequest):
    try:
        reference = book_flight(
            request.number,
            request.departure_utc,
            request.passengers,
            request.email,
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error

    return {"reference": reference, "status": "CONFIRMED"}