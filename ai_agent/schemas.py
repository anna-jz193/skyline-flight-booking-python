from typing import Literal
from datetime import date

from pydantic import BaseModel, Field, model_validator


class FlightSearchRequest(BaseModel):

    origin: str = Field(
        pattern=r"^[A-Z]{3}$",
        description="Three-letter IATA origin airport code",
    )

    destination: str = Field(
        pattern=r"^[A-Z]{3}$",
        description="Three-letter IATA destination airport code",
    )

    departure_date: date = Field(
        description="Departure date in YYYY-MM-DD format",
    )

    passengers: int = Field(
        ge=1,
        strict=True,
        description="Number of passengers",
    )

    @model_validator(mode="after")
    def validate_route(self):
        if self.origin == self.destination:
            raise ValueError(
                "Origin and destination must be different."
            )

        return self



class FlightSearchDraft(BaseModel):

    origin: str | None = Field(
        default=None,
        description="Origin airport code, or null if unknown",
    )

    destination: str | None = Field(
        default=None,
        description="Destination airport code, or null if unknown",
    )

    departure_date: date | None = Field(
        default=None,
        description="Departure date, or null if unknown",
    )

    passengers: int | None = Field(
        default=None,
        strict=True,
        description="Passenger count, or null if unknown",
    )

    def missing_fields(self) -> list[str]:

        required_fields = (
            "origin",
            "destination",
            "departure_date",
            "passengers",
        )

        return [
            field
            for field in required_fields
            if getattr(self, field) is None
        ]

    def is_complete(self) -> bool:

        return not self.missing_fields()

    def to_request(self) -> FlightSearchRequest:

        return FlightSearchRequest.model_validate(
            self.model_dump()
        )




class AgentDecision(BaseModel):

    status: Literal[
        "READY_FOR_SEARCH",
        "CLARIFICATION_REQUIRED",
        "VALIDATION_FAILED",
    ]

    message: str

    missing_fields: list[str] = Field(
        default_factory=list
    )

    request: FlightSearchRequest | None = None
