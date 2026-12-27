"""Machine-readable dispatch exports for CSV and GeoJSON consumers."""

from __future__ import annotations

import csv
import io
import json

from .engine import RoutingPlan
from .models import Scenario

_CSV_FIELDS = (
    "scenario",
    "route_number",
    "vehicle_id",
    "stop_sequence",
    "stop_id",
    "latitude",
    "longitude",
    "demand_kg",
    "service_minutes",
    "route_distance_km",
    "route_load_kg",
    "capacity_kg",
    "capacity_utilization_pct",
    "driving_minutes",
    "route_total_minutes",
)


def export_csv(scenario: Scenario, plan: RoutingPlan) -> str:
    """Return a flat, one-row-per-stop CSV dispatch manifest."""
    stops_by_id = {stop.id: stop for stop in scenario.stops}
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=_CSV_FIELDS, lineterminator="\n")
    writer.writeheader()

    for route_number, route in enumerate(plan.routes, start=1):
        for sequence, stop_id in enumerate(route.stop_ids, start=1):
            stop = stops_by_id[stop_id]
            writer.writerow(
                {
                    "scenario": plan.scenario_name,
                    "route_number": route_number,
                    "vehicle_id": route.vehicle_id,
                    "stop_sequence": sequence,
                    "stop_id": stop.id,
                    "latitude": stop.coordinate.latitude,
                    "longitude": stop.coordinate.longitude,
                    "demand_kg": round(stop.demand_kg, 3),
                    "service_minutes": round(stop.service_minutes, 2),
                    "route_distance_km": round(route.distance_km, 3),
                    "route_load_kg": round(route.load_kg, 3),
                    "capacity_kg": round(route.capacity_kg, 3),
                    "capacity_utilization_pct": round(route.capacity_utilization_pct, 2),
                    "driving_minutes": round(route.driving_minutes, 2),
                    "route_total_minutes": round(route.total_vehicle_minutes, 2),
                }
            )
    return output.getvalue()


def export_geojson(
    scenario: Scenario,
    plan: RoutingPlan,
    *,
    indent: int | None = 2,
) -> str:
    """Return a GeoJSON FeatureCollection with route lines and ordered stop points."""
    stops_by_id = {stop.id: stop for stop in scenario.stops}
    features: list[dict[str, object]] = []

    for route_number, route in enumerate(plan.routes, start=1):
        route_stops = [stops_by_id[stop_id] for stop_id in route.stop_ids]
        coordinates = [
            [scenario.depot.longitude, scenario.depot.latitude],
            *[
                [stop.coordinate.longitude, stop.coordinate.latitude]
                for stop in route_stops
            ],
            [scenario.depot.longitude, scenario.depot.latitude],
        ]
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "LineString", "coordinates": coordinates},
                "properties": {
                    "feature_type": "route",
                    "scenario": plan.scenario_name,
                    "route_number": route_number,
                    "vehicle_id": route.vehicle_id,
                    "stop_ids": list(route.stop_ids),
                    "distance_km": round(route.distance_km, 3),
                    "load_kg": round(route.load_kg, 3),
                    "capacity_kg": round(route.capacity_kg, 3),
                    "capacity_utilization_pct": round(route.capacity_utilization_pct, 2),
                    "driving_minutes": round(route.driving_minutes, 2),
                    "service_minutes": round(route.service_minutes, 2),
                    "total_vehicle_minutes": round(route.total_vehicle_minutes, 2),
                },
            }
        )
        for sequence, stop in enumerate(route_stops, start=1):
            features.append(
                {
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": [
                            stop.coordinate.longitude,
                            stop.coordinate.latitude,
                        ],
                    },
                    "properties": {
                        "feature_type": "collection_stop",
                        "scenario": plan.scenario_name,
                        "route_number": route_number,
                        "vehicle_id": route.vehicle_id,
                        "sequence": sequence,
                        "stop_id": stop.id,
                        "demand_kg": round(stop.demand_kg, 3),
                        "service_minutes": round(stop.service_minutes, 2),
                    },
                }
            )

    collection = {
        "type": "FeatureCollection",
        "name": plan.scenario_name,
        "features": features,
    }
    return json.dumps(collection, indent=indent, sort_keys=True) + "\n"
