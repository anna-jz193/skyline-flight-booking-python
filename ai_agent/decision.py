
from pydantic import ValidationError

from ai_agent.schemas import (
    AgentDecision,
    FlightSearchDraft,
)


FIELD_QUESTIONS = {
    "origin": "Which airport are you departing from?",
    "destination": "Which airport are you flying to?",
    "departure_date": "What is your departure date?",
    "passengers": "How many passengers are traveling?",
}


def build_clarification_message(
    missing_fields: list[str],
) -> str:

    questions = [
        FIELD_QUESTIONS[field]
        for field in missing_fields
    ]

    return " ".join(questions)


def decide_next_action(
    draft: FlightSearchDraft,
) -> AgentDecision:

    missing = draft.missing_fields()

    if missing:
        return AgentDecision(
            status="CLARIFICATION_REQUIRED",
            message=build_clarification_message(
                missing
            ),
            missing_fields=missing,
        )

    try:
        request = draft.to_request()

    except ValidationError:
        return AgentDecision(
            status="VALIDATION_FAILED",
            message=(
                "Some flight search details are invalid. "
                "Please check your route, departure date, "
                "and passenger count."
            ),
        )

    return AgentDecision(
        status="READY_FOR_SEARCH",
        message="Your flight search details are ready.",
        request=request,
    )
