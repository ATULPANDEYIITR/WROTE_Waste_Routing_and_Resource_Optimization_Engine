"""Routing engine unit tests."""

from __future__ import annotations

import unittest

from wrote.engine import WasteRoutingEngine, haversine_km
from wrote.errors import InfeasibleScenarioError
from wrote.models import Coordinate, Scenario


def make_scenario(
    *,
    vehicles: list[dict[str, object]] | None = None,
    stops: list[dict[str, object]] | None = None,
    road_factor: float = 1.25,
) -> Scenario:
    payload: dict[str, object] = {
        "name": "unit test",
        "depot": {"latitude": 0, "longitude": 0},
        "road_factor": road_factor,
        "vehicles": vehicles
        if vehicles is not None
        else [
            {"id": "truck-a", "capacity_kg": 600, "average_speed_kmh": 30},
            {"id": "truck-b", "capacity_kg": 600, "average_speed_kmh": 30},
        ],
        "stops": stops
        if stops is not None
        else [
            {
                "id": "A",
                "latitude": 0.01,
                "longitude": 0,
                "demand_kg": 400,
                "service_minutes": 5,
            },
            {
                "id": "B",
                "latitude": 0.02,
                "longitude": 0,
                "demand_kg": 300,
                "service_minutes": 5,
            },
            {
                "id": "C",
                "latitude": 0,
                "longitude": 0.01,
                "demand_kg": 250,
                "service_minutes": 5,
            },
            {
                "id": "D",
                "latitude": -0.01,
                "longitude": 0,
                "demand_kg": 200,
                "service_minutes": 5,
            },
        ],
    }
    return Scenario.from_mapping(payload)


class DistanceTests(unittest.TestCase):
    def test_one_degree_latitude_is_about_111_2_km(self) -> None:
        distance = haversine_km(
            Coordinate(latitude=0, longitude=0),
            Coordinate(latitude=1, longitude=0),
        )
        self.assertAlmostEqual(distance, 111.195, places=2)

    def test_same_coordinate_has_zero_distance(self) -> None:
        point = Coordinate(latitude=26.8, longitude=80.9)
        self.assertEqual(haversine_km(point, point), 0)


class RoutingTests(unittest.TestCase):
    def test_every_stop_is_served_exactly_once(self) -> None:
        scenario = make_scenario()
        plan = WasteRoutingEngine().solve(scenario)
        served = [stop_id for route in plan.routes for stop_id in route.stop_ids]
        self.assertEqual(sorted(served), sorted(stop.id for stop in scenario.stops))
        self.assertEqual(len(served), len(set(served)))
        self.assertEqual(plan.stops_served, len(scenario.stops))

    def test_vehicle_capacity_is_never_exceeded(self) -> None:
        plan = WasteRoutingEngine().solve(make_scenario())
        for route in plan.routes:
            self.assertLessEqual(route.load_kg, route.capacity_kg)

    def test_service_time_is_included_in_route_duration(self) -> None:
        scenario = make_scenario(
            vehicles=[{"id": "truck", "capacity_kg": 100, "average_speed_kmh": 30}],
            stops=[
                {
                    "id": "A",
                    "latitude": 0.01,
                    "longitude": 0,
                    "demand_kg": 50,
                    "service_minutes": 17,
                }
            ],
        )
        route = WasteRoutingEngine().solve(scenario).routes[0]
        self.assertEqual(route.service_minutes, 17)
        self.assertGreater(route.total_vehicle_minutes, 17)

    def test_road_factor_scales_route_distance(self) -> None:
        stop = {
            "id": "A",
            "latitude": 0.01,
            "longitude": 0,
            "demand_kg": 10,
            "service_minutes": 0,
        }
        vehicle = [{"id": "truck", "capacity_kg": 20, "average_speed_kmh": 30}]
        baseline = WasteRoutingEngine().solve(
            make_scenario(vehicles=vehicle, stops=[stop], road_factor=1)
        )
        adjusted = WasteRoutingEngine().solve(
            make_scenario(vehicles=vehicle, stops=[stop], road_factor=1.5)
        )
        self.assertAlmostEqual(adjusted.total_distance_km / baseline.total_distance_km, 1.5)

    def test_route_time_limit_is_enforced(self) -> None:
        scenario = make_scenario(
            vehicles=[
                {
                    "id": "truck",
                    "capacity_kg": 100,
                    "average_speed_kmh": 20,
                    "max_route_minutes": 8,
                }
            ],
            stops=[
                {
                    "id": "A",
                    "latitude": 0.01,
                    "longitude": 0,
                    "demand_kg": 50,
                    "service_minutes": 1,
                }
            ],
        )
        with self.assertRaises(InfeasibleScenarioError):
            WasteRoutingEngine().solve(scenario)

    def test_insufficient_capacity_is_reported(self) -> None:
        scenario = make_scenario(
            vehicles=[{"id": "truck", "capacity_kg": 10}],
            stops=[
                {
                    "id": "oversized",
                    "latitude": 0.01,
                    "longitude": 0,
                    "demand_kg": 11,
                }
            ],
        )
        with self.assertRaisesRegex(InfeasibleScenarioError, "oversized"):
            WasteRoutingEngine().solve(scenario)

    def test_total_fleet_capacity_is_checked_before_route_construction(self) -> None:
        scenario = make_scenario(
            vehicles=[{"id": "truck", "capacity_kg": 10}],
            stops=[
                {"id": "A", "latitude": 0.01, "longitude": 0, "demand_kg": 6},
                {"id": "B", "latitude": 0.02, "longitude": 0, "demand_kg": 6},
            ],
        )
        with self.assertRaisesRegex(InfeasibleScenarioError, "total fleet capacity"):
            WasteRoutingEngine().solve(scenario)

    def test_empty_stop_list_returns_empty_plan(self) -> None:
        plan = WasteRoutingEngine().solve(make_scenario(stops=[]))
        self.assertEqual(plan.routes, ())
        self.assertEqual(plan.stops_served, 0)
        self.assertEqual(plan.total_distance_km, 0)

    def test_output_is_deterministic(self) -> None:
        scenario = make_scenario()
        first = WasteRoutingEngine().solve(scenario).to_dict()
        second = WasteRoutingEngine().solve(scenario).to_dict()
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
