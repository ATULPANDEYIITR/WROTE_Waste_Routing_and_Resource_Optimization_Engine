"""CSV and GeoJSON export tests."""

from __future__ import annotations

import csv
import io
import json
import unittest

from wrote.engine import WasteRoutingEngine
from wrote.exports import export_csv, export_geojson
from wrote.models import Scenario


class DispatchExportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.scenario = Scenario.from_mapping(
            {
                "name": "export test",
                "depot": {"latitude": 26.8, "longitude": 80.9},
                "vehicles": [{"id": "truck-1", "capacity_kg": 100}],
                "stops": [
                    {
                        "id": "stop-a",
                        "latitude": 26.81,
                        "longitude": 80.91,
                        "demand_kg": 40,
                        "service_minutes": 4,
                    },
                    {
                        "id": "stop-b",
                        "latitude": 26.82,
                        "longitude": 80.92,
                        "demand_kg": 30,
                        "service_minutes": 5,
                    },
                ],
            }
        )
        self.plan = WasteRoutingEngine().solve(self.scenario)

    def test_csv_contains_one_ordered_row_per_stop(self) -> None:
        rows = list(csv.DictReader(io.StringIO(export_csv(self.scenario, self.plan))))
        self.assertEqual(len(rows), 2)
        self.assertEqual({row["stop_id"] for row in rows}, {"stop-a", "stop-b"})
        self.assertEqual([row["stop_sequence"] for row in rows], ["1", "2"])
        self.assertTrue(all(row["vehicle_id"] == "truck-1" for row in rows))
        self.assertTrue(all(float(row["route_load_kg"]) == 70 for row in rows))

    def test_geojson_contains_a_closed_route_and_ordered_stop_points(self) -> None:
        payload = json.loads(export_geojson(self.scenario, self.plan))
        routes = [
            feature
            for feature in payload["features"]
            if feature["properties"]["feature_type"] == "route"
        ]
        stops = [
            feature
            for feature in payload["features"]
            if feature["properties"]["feature_type"] == "collection_stop"
        ]
        self.assertEqual(len(routes), 1)
        self.assertEqual(len(stops), 2)
        coordinates = routes[0]["geometry"]["coordinates"]
        self.assertEqual(coordinates[0], coordinates[-1])
        self.assertEqual(
            [feature["properties"]["sequence"] for feature in stops],
            [1, 2],
        )
        stops_by_id = {stop.id: stop for stop in self.scenario.stops}
        first_stop_id = stops[0]["properties"]["stop_id"]
        first_stop = stops_by_id[first_stop_id]
        expected_coordinates = [
            first_stop.coordinate.longitude,
            first_stop.coordinate.latitude,
        ]
        self.assertEqual(stops[0]["geometry"]["coordinates"], expected_coordinates)

    def test_empty_scenario_exports_valid_empty_collections(self) -> None:
        empty_scenario = Scenario.from_mapping(
            {
                "name": "empty",
                "depot": {"latitude": 0, "longitude": 0},
                "vehicles": [{"id": "truck-1", "capacity_kg": 100}],
                "stops": [],
            }
        )
        empty_plan = WasteRoutingEngine().solve(empty_scenario)
        rows = list(csv.DictReader(io.StringIO(export_csv(empty_scenario, empty_plan))))
        geojson = json.loads(export_geojson(empty_scenario, empty_plan))
        self.assertEqual(rows, [])
        self.assertEqual(geojson["type"], "FeatureCollection")
        self.assertEqual(geojson["features"], [])


if __name__ == "__main__":
    unittest.main()
