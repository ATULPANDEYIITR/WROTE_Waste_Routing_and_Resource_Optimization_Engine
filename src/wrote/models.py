"""Validated, immutable domain models for waste collection scenarios."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from math import isfinite
from typing import Any

from .errors import ScenarioValidationError


def _object(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ScenarioValidationError(f"{label} must be a JSON object.")
    return value


def _array(value: Any, label: str) -> list[Any]:
    if not isinstance(value, list):
        raise ScenarioValidationError(f"{label} must be a JSON array.")
    return value


def _identifier(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ScenarioValidationError(f"{label} must be a non-empty string.")
    return value.strip()


def _number(value: Any, label: str, *, minimum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ScenarioValidationError(f"{label} must be a number.")
    try:
        number = float(value)
    except (OverflowError, ValueError):
        raise ScenarioValidationError(f"{label} must be finite.") from None
    if not isfinite(number):
        raise ScenarioValidationError(f"{label} must be finite.")
    if minimum is not None and number < minimum:
        raise ScenarioValidationError(f"{label} must be at least {minimum:g}.")
    return number


@dataclass(frozen=True, slots=True)
class Coordinate:
    latitude: float
    longitude: float

    @classmethod
    def from_mapping(cls, value: Any, label: str) -> Coordinate:
        data = _object(value, label)
        latitude = _number(data.get("latitude"), f"{label}.latitude")
        longitude = _number(data.get("longitude"), f"{label}.longitude")
        if not -90 <= latitude <= 90:
            raise ScenarioValidationError(f"{label}.latitude must be between -90 and 90.")
        if not -180 <= longitude <= 180:
            raise ScenarioValidationError(f"{label}.longitude must be between -180 and 180.")
        return cls(latitude=latitude, longitude=longitude)


@dataclass(frozen=True, slots=True)
class CollectionStop:
    id: str
    coordinate: Coordinate
    demand_kg: float
    service_minutes: float


@dataclass(frozen=True, slots=True)
class Vehicle:
    id: str
    capacity_kg: float
    average_speed_kmh: float
    max_route_minutes: float | None


@dataclass(frozen=True, slots=True)
class Scenario:
    name: str
    depot: Coordinate
    vehicles: tuple[Vehicle, ...]
    stops: tuple[CollectionStop, ...]
    road_factor: float = 1.25

    @classmethod
    def from_mapping(cls, value: Any) -> Scenario:
        data = _object(value, "scenario")
        name_value = data.get("name", "WROTE waste collection scenario")
        name = _identifier(name_value, "scenario.name")
        depot = Coordinate.from_mapping(data.get("depot"), "depot")

        raw_vehicles = _array(data.get("vehicles"), "vehicles")
        if not raw_vehicles:
            raise ScenarioValidationError("vehicles must contain at least one vehicle.")

        vehicles: list[Vehicle] = []
        for index, raw_vehicle in enumerate(raw_vehicles):
            label = f"vehicles[{index}]"
            item = _object(raw_vehicle, label)
            vehicle_id = _identifier(item.get("id"), f"{label}.id")
            capacity = _number(item.get("capacity_kg"), f"{label}.capacity_kg", minimum=0)
            if capacity == 0:
                raise ScenarioValidationError(f"{label}.capacity_kg must be greater than zero.")
            speed = _number(
                item.get("average_speed_kmh", 25),
                f"{label}.average_speed_kmh",
                minimum=0,
            )
            if speed == 0:
                raise ScenarioValidationError(
                    f"{label}.average_speed_kmh must be greater than zero."
                )
            max_minutes_value = item.get("max_route_minutes")
            max_minutes = None
            if max_minutes_value is not None:
                max_minutes = _number(
                    max_minutes_value,
                    f"{label}.max_route_minutes",
                    minimum=0,
                )
                if max_minutes == 0:
                    raise ScenarioValidationError(
                        f"{label}.max_route_minutes must be greater than zero when provided."
                    )
            vehicles.append(
                Vehicle(
                    id=vehicle_id,
                    capacity_kg=capacity,
                    average_speed_kmh=speed,
                    max_route_minutes=max_minutes,
                )
            )

        vehicle_ids = [vehicle.id for vehicle in vehicles]
        if len(vehicle_ids) != len(set(vehicle_ids)):
            raise ScenarioValidationError("vehicle IDs must be unique.")

        raw_stops = _array(data.get("stops"), "stops")
        stops: list[CollectionStop] = []
        for index, raw_stop in enumerate(raw_stops):
            label = f"stops[{index}]"
            item = _object(raw_stop, label)
            stop_id = _identifier(item.get("id"), f"{label}.id")
            coordinate = Coordinate.from_mapping(item, label)
            demand = _number(item.get("demand_kg"), f"{label}.demand_kg", minimum=0)
            if demand == 0:
                raise ScenarioValidationError(f"{label}.demand_kg must be greater than zero.")
            service = _number(item.get("service_minutes", 0), f"{label}.service_minutes", minimum=0)
            stops.append(
                CollectionStop(
                    id=stop_id,
                    coordinate=coordinate,
                    demand_kg=demand,
                    service_minutes=service,
                )
            )

        stop_ids = [stop.id for stop in stops]
        if len(stop_ids) != len(set(stop_ids)):
            raise ScenarioValidationError("collection stop IDs must be unique.")

        road_factor = _number(data.get("road_factor", 1.25), "road_factor", minimum=1)
        return cls(
            name=name,
            depot=depot,
            vehicles=tuple(vehicles),
            stops=tuple(stops),
            road_factor=road_factor,
        )
