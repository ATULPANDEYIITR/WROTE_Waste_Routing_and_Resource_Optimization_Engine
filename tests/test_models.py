"""Scenario contract and validation tests."""

from __future__ import annotations

import copy
import unittest

from wrote.errors import ScenarioValidationError
from wrote.models import Scenario


VALID = {
    "depot": {"latitude": 0, "longitude": 0},
    "vehicles": [{"id": "truck-1", "capacity_kg": 100}],
    "stops": [
        {"id": "stop-1", "latitude": 1, "longitude": 1, "demand_kg": 10}
    ],
}


class ScenarioValidationTests(unittest.TestCase):
    def test_valid_scenario_uses_documented_defaults(self) -> None:
        scenario = Scenario.from_mapping(VALID)
        self.assertEqual(scenario.road_factor, 1.25)
        self.assertEqual(scenario.vehicles[0].average_speed_kmh, 25)
        self.assertEqual(scenario.stops[0].service_minutes, 0)

    def test_latitude_out_of_range_is_rejected(self) -> None:
        payload = copy.deepcopy(VALID)
        payload["stops"][0]["latitude"] = 91
        with self.assertRaises(ScenarioValidationError):
            Scenario.from_mapping(payload)

    def test_longitude_out_of_range_is_rejected(self) -> None:
        payload = copy.deepcopy(VALID)
        payload["depot"]["longitude"] = 181
        with self.assertRaises(ScenarioValidationError):
            Scenario.from_mapping(payload)

    def test_non_finite_numbers_are_rejected(self) -> None:
        payload = copy.deepcopy(VALID)
        payload["stops"][0]["demand_kg"] = float("nan")
        with self.assertRaises(ScenarioValidationError):
            Scenario.from_mapping(payload)

    def test_numeric_conversion_overflow_is_rejected(self) -> None:
        payload = copy.deepcopy(VALID)
        payload["road_factor"] = 10**10000
        with self.assertRaisesRegex(ScenarioValidationError, "finite"):
            Scenario.from_mapping(payload)

    def test_boolean_is_not_accepted_as_a_number(self) -> None:
        payload = copy.deepcopy(VALID)
        payload["vehicles"][0]["capacity_kg"] = True
        with self.assertRaises(ScenarioValidationError):
            Scenario.from_mapping(payload)

    def test_duplicate_vehicle_ids_are_rejected(self) -> None:
        payload = copy.deepcopy(VALID)
        payload["vehicles"].append({"id": "truck-1", "capacity_kg": 100})
        with self.assertRaisesRegex(ScenarioValidationError, "vehicle IDs"):
            Scenario.from_mapping(payload)

    def test_duplicate_stop_ids_are_rejected(self) -> None:
        payload = copy.deepcopy(VALID)
        payload["stops"].append(
            {"id": "stop-1", "latitude": 2, "longitude": 2, "demand_kg": 5}
        )
        with self.assertRaisesRegex(ScenarioValidationError, "stop IDs"):
            Scenario.from_mapping(payload)

    def test_zero_demand_is_rejected(self) -> None:
        payload = copy.deepcopy(VALID)
        payload["stops"][0]["demand_kg"] = 0
        with self.assertRaises(ScenarioValidationError):
            Scenario.from_mapping(payload)

    def test_empty_fleet_is_rejected(self) -> None:
        payload = copy.deepcopy(VALID)
        payload["vehicles"] = []
        with self.assertRaises(ScenarioValidationError):
            Scenario.from_mapping(payload)

    def test_road_factor_below_one_is_rejected(self) -> None:
        payload = copy.deepcopy(VALID)
        payload["road_factor"] = 0.9
        with self.assertRaises(ScenarioValidationError):
            Scenario.from_mapping(payload)


if __name__ == "__main__":
    unittest.main()