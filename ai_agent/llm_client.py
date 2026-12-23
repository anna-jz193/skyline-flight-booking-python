
from time import perf_counter

from google import genai
from google.genai import types
from pydantic import ValidationError

from ai_agent.config import get_settings
from ai_agent.schemas import FlightSearchDraft
from ai_agent.decision import decide_next_action


def extract_flight_draft(
    user_input: str,
) -> FlightSearchDraft:

    api_key, model = get_settings()

    client = genai.Client(api_key=api_key)

    instructions = (
        "Extract flight search parameters from "
        "the user's request. "
        "Use uppercase three-letter IATA airport codes "
        "when unambiguous. "
        "Use YYYY-MM-DD for departure dates. "
        "Return the passenger count as an integer. "
        "Never assume a default passenger count. "
        "Never invent flight availability or prices."
    )

    config = types.GenerateContentConfig(
        system_instruction=instructions,
        temperature=0.0,
        max_output_tokens=512,
        response_mime_type="application/json",
        response_schema=FlightSearchDraft,
    )

    start = perf_counter()

    response = client.models.generate_content(
        model=model,
        contents=user_input,
        config=config,
    )

    elapsed = perf_counter() - start

    print("\n--- Raw Gemini Response ---")
    print(response.text)

    print("\n--- Performance Metrics ---")
    print("Model:", response.model_version)
    print(f"Latency: {elapsed:.3f} seconds")

    if response.candidates:
        print(
            "Finish reason:",
            response.candidates[0].finish_reason,
        )

    usage = response.usage_metadata

    if usage:
        print("Input tokens:", usage.prompt_token_count)
        print("Output tokens:", usage.candidates_token_count)
        print("Thinking tokens:", usage.thoughts_token_count)
        print("Total tokens:", usage.total_token_count)

    if not response.text:
        raise ValueError("Gemini returned an empty response.")

    draft = FlightSearchDraft.model_validate_json(
    response.text
    )

    return draft



def main():

    user_input = "Find flights from SFO to SEA."

    try:
        draft = extract_flight_draft(user_input)

        print("\n--- Extracted Flight Draft ---")
        print(draft.model_dump_json(indent=2))

        decision = decide_next_action(draft)

        print("\n--- Agent Decision ---")
        print(decision.model_dump_json(indent=2))

    except ValidationError as error:
        print("\n--- Extraction Validation Failed ---")
        print(error)


if __name__ == "__main__":
    main()
