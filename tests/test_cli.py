"""Command-line integration tests."""

from __future__ import annotations

import contextlib
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path

from wrote.cli import main

SCENARIO = {
    "name": "CLI test",
    "depot": {"latitude": 0, "longitude": 0},
    "vehicles": [{"id": "truck-1", "capacity_kg": 100}],
    "stops": [
        {
            "id": "stop-1",
            "latitude": 0.01,
            "longitude": 0,
            "demand_kg": 50,
            "service_minutes": 3,
        }
    ],
}


class CliTests(unittest.TestCase):
    def test_solve_writes_json_to_stdout(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            scenario_path = Path(directory) / "scenario.json"
            scenario_path.write_text(json.dumps(SCENARIO), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                result = main(["solve", str(scenario_path)])
        self.assertEqual(result, 0)
        payload = json.loads(output.getvalue())
        self.assertEqual(payload["summary"]["stops_served"], 1)

    def test_solve_exports_csv_to_stdout(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            scenario_path = Path(directory) / "scenario.json"
            scenario_path.write_text(json.dumps(SCENARIO), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                result = main(["solve", str(scenario_path), "--format", "csv"])
        rows = list(csv.DictReader(io.StringIO(output.getvalue())))
        self.assertEqual(result, 0)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["stop_id"], "stop-1")

    def test_solve_exports_geojson_to_stdout(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            scenario_path = Path(directory) / "scenario.json"
            scenario_path.write_text(json.dumps(SCENARIO), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                result = main(["solve", str(scenario_path), "--format", "geojson"])
        payload = json.loads(output.getvalue())
        self.assertEqual(result, 0)
        self.assertEqual(payload["type"], "FeatureCollection")
        self.assertEqual(len(payload["features"]), 2)

    def test_compact_is_rejected_for_csv(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            scenario_path = Path(directory) / "scenario.json"
            scenario_path.write_text(json.dumps(SCENARIO), encoding="utf-8")
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                result = main(
                    ["solve", str(scenario_path), "--format", "csv", "--compact"]
                )
        self.assertEqual(result, 2)
        self.assertIn("only with JSON and GeoJSON", errors.getvalue())

    def test_solve_writes_output_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            scenario_path = Path(directory) / "scenario.json"
            output_path = Path(directory) / "plan.json"
            scenario_path.write_text(json.dumps(SCENARIO), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                result = main(["solve", str(scenario_path), "--output", str(output_path)])
            self.assertEqual(result, 0)
            written_plan = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertEqual(written_plan["summary"]["stops_served"], 1)
            self.assertIn("Route plan written", output.getvalue())

    def test_input_and_output_cannot_be_the_same_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            scenario_path = Path(directory) / "scenario.json"
            scenario_path.write_text(json.dumps(SCENARIO), encoding="utf-8")
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                result = main(["solve", str(scenario_path), "--output", str(scenario_path)])
        self.assertEqual(result, 2)
        self.assertIn("must differ", errors.getvalue())

    def test_invalid_json_returns_a_clear_error(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            scenario_path = Path(directory) / "broken.json"
            scenario_path.write_text("{not json", encoding="utf-8")
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                result = main(["solve", str(scenario_path)])
        self.assertEqual(result, 2)
        self.assertIn("Invalid JSON", errors.getvalue())


if __name__ == "__main__":
    unittest.main()