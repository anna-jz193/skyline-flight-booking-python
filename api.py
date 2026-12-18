from datetime import date
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException, Query, Depends
from pydantic import BaseModel, Field

from book_flight import book_flight

from search_flights import search_flights

from cancel_booking import cancel_booking
from lookup_booking import lookup_booking

from pathlib import Path
from fastapi.staticfiles import StaticFiles

import os
from secrets import compare_digest

from fastapi.security import APIKeyHeader

from flight_sales import DB_PATH, list_flights_page, set_sales_status

app = FastAPI(title="Skyline Flight Booking API")
WEB_DIR = Path(__file__).resolve().parent / "web"
app.mount("/web", StaticFiles(directory=WEB_DIR, html=True), name="web")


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
EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
class BookingRequest(BaseModel):
    number: str = Field(min_length=1)
    departure_utc: str = Field(min_length=1)
    passengers: int = Field(ge=1, strict=True)
    email: str = Field(pattern=EMAIL_PATTERN)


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



# check if the booking details 
class BookingAccess(BaseModel):
    reference: str = Field(pattern=r"^[0-9a-fA-F]{32}$")
    email: str = Field(pattern=EMAIL_PATTERN)


@app.post("/bookings/lookup")
def get_booking(request: BookingAccess):
    booking = lookup_booking(request.reference, request.email)

    if booking is None:
        raise HTTPException(
            status_code=404,
            detail="No booking found for that reference and email.",
        )

    return dict(booking)


@app.post("/bookings/cancel")
def cancel_existing_booking(request: BookingAccess):
    try:
        changed = cancel_booking(request.reference, request.email)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error

    return {"status": "CANCELLED", "changed": changed}



ops_key_header = APIKeyHeader(name="X-Ops-Key", auto_error=False)


def require_operator(provided_key: Optional[str] = Depends(ops_key_header)):
    expected_key = os.environ.get("SKYLINE_OPS_KEY")

    if not expected_key:
        raise HTTPException(
            status_code=503,
            detail="Operations access is not configured.",
        )

    if not provided_key or not compare_digest(
        provided_key.encode(), expected_key.encode()
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid operations key.",
            headers={"WWW-Authenticate": "APIKey"},
        )


class SalesChange(BaseModel):
    number: str = Field(min_length=1)
    departure_utc: str = Field(min_length=1)
    sales_status: Literal["OPEN", "PAUSED"]


@app.get("/ops/flights", dependencies=[Depends(require_operator)])
def get_operations_flights(
    limit: int = Query(default=50, ge=1, le=100),
    cursor: Optional[str] = Query(default=None, min_length=1, max_length=2048),
    number: Optional[str] = Query(default=None, min_length=1, max_length=32),
):
    try:
        return list_flights_page(DB_PATH, limit, cursor, number)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.patch("/ops/flights/sales", dependencies=[Depends(require_operator)])
def change_flight_sales(request: SalesChange):
    try:
        set_sales_status(
            request.number,
            request.departure_utc,
            request.sales_status,
        )
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error

    return {
        "number": request.number.strip().upper(),
        "departure_utc": request.departure_utc,
        "sales_status": request.sales_status,
    }
