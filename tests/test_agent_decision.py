
import unittest

from ai_agent.decision import decide_next_action
from ai_agent.schemas import FlightSearchDraft


class TestAgentDecision(unittest.TestCase):

    def setUp(self):

        self.valid_data = {
            "origin": "SFO",
            "destination": "SEA",
            "departure_date": "2027-06-01",
            "passengers": 2,
        }

    def test_complete_valid_request(self):

        draft = FlightSearchDraft.model_validate(
            self.valid_data
        )

        decision = decide_next_action(draft)

        self.assertEqual(
            decision.status,
            "READY_FOR_SEARCH",
        )

        self.assertIsNotNone(decision.request)
        self.assertEqual(decision.request.origin, "SFO")
        self.assertEqual(decision.request.passengers, 2)
        self.assertEqual(decision.missing_fields, [])

    def test_missing_date_and_passengers(self):

        draft = FlightSearchDraft(
            origin="SFO",
            destination="SEA",
        )

        decision = decide_next_action(draft)

        self.assertEqual(
            decision.status,
            "CLARIFICATION_REQUIRED",
        )

        self.assertEqual(
            decision.missing_fields,
            ["departure_date", "passengers"],
        )

        self.assertIn(
            "What is your departure date?",
            decision.message,
        )

        self.assertIn(
            "How many passengers are traveling?",
            decision.message,
        )

        self.assertIsNone(decision.request)

    def test_missing_origin(self):

        draft = FlightSearchDraft(
            destination="SEA"
        )

        decision = decide_next_action(draft)

        self.assertEqual(
            decision.status,
            "CLARIFICATION_REQUIRED",
        )

        self.assertEqual(
            decision.missing_fields,
            ["origin", "departure_date", "passengers"],
        )

        self.assertIsNone(decision.request)

    def test_empty_request(self):

        draft = FlightSearchDraft()

        decision = decide_next_action(draft)

        self.assertEqual(
            decision.status,
            "CLARIFICATION_REQUIRED",
        )

        self.assertEqual(
            len(decision.missing_fields),
            4,
        )

        self.assertIsNone(decision.request)

    def test_invalid_route(self):

        data = {
            **self.valid_data,
            "destination": "SFO",
        }

        draft = FlightSearchDraft.model_validate(data)

        decision = decide_next_action(draft)

        self.assertEqual(
            decision.status,
            "VALIDATION_FAILED",
        )

        self.assertIsNone(decision.request)

    def test_invalid_passenger_count(self):

        data = {
            **self.valid_data,
            "passengers": 0,
        }

        draft = FlightSearchDraft.model_validate(data)

        decision = decide_next_action(draft)

        self.assertEqual(
            decision.status,
            "VALIDATION_FAILED",
        )

        self.assertIsNone(decision.request)


if __name__ == "__main__":
    unittest.main()
