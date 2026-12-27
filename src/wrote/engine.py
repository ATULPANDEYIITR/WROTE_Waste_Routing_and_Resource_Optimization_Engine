"""Deterministic capacity-constrained vehicle routing heuristic."""

from __future__ import annotations

from dataclasses import dataclass
from math import asin, cos, radians, sin, sqrt

from .errors import InfeasibleScenarioError
from .models import Coordinate, Scenario

_EARTH_RADIUS_KM = 6371.0088
_EPSILON = 1e-9


def haversine_km(origin: Coordinate, destination: Coordinate) -> float:
    """Return great-circle distance between two coordinates in kilometres."""
    lat1 = radians(origin.latitude)
    lat2 = radians(destination.latitude)
    delta_lat = lat2 - lat1
    delta_lon = radians(destination.longitude - origin.longitude)
    value = sin(delta_lat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(delta_lon / 2) ** 2
    return 2 * _EARTH_RADIUS_KM * asin(sqrt(min(1.0, value)))


@dataclass(frozen=True, slots=True)
class PlannedRoute:
    vehicle_id: str
    stop_ids: tuple[str, ...]
    distance_km: float
    load_kg: float
    capacity_kg: float
    driving_minutes: float
    service_minutes: float

    @property
    def total_vehicle_minutes(self) -> float:
        return self.driving_minutes + self.service_minutes

    @property
    def capacity_utilization_pct(self) -> float:
        return self.load_kg / self.capacity_kg * 100

    def to_dict(self) -> dict[str, object]:
        return {
            "vehicle_id": self.vehicle_id,
            "stop_ids": list(self.stop_ids),
            "distance_km": round(self.distance_km, 3),
            "load_kg": round(self.load_kg, 3),
            "capacity_kg": round(self.capacity_kg, 3),
            "capacity_utilization_pct": round(self.capacity_utilization_pct, 2),
            "driving_minutes": round(self.driving_minutes, 2),
            "service_minutes": round(self.service_minutes, 2),
            "total_vehicle_minutes": round(self.total_vehicle_minutes, 2),
        }


@dataclass(frozen=True, slots=True)
class RoutingPlan:
    scenario_name: str
    routes: tuple[PlannedRoute, ...]
    stops_served: int
    total_waste_kg: float

    @property
    def total_distance_km(self) -> float:
        return sum(route.distance_km for route in self.routes)

    @property
    def total_vehicle_minutes(self) -> float:
        return sum(route.total_vehicle_minutes for route in self.routes)

    def to_dict(self) -> dict[str, object]:
        return {
            "scenario": self.scenario_name,
            "algorithm": "deterministic_greedy_insertion_2opt",
            "distance_model": "haversine_distance_times_road_factor",
            "summary": {
                "stops_served": self.stops_served,
                "vehicles_used": len(self.routes),
                "total_waste_kg": round(self.total_waste_kg, 3),
                "total_distance_km": round(self.total_distance_km, 3),
                "total_vehicle_minutes": round(self.total_vehicle_minutes, 2),
            },
            "routes": [route.to_dict() for route in self.routes],
        }


class WasteRoutingEngine:
    """Build feasible collection routes using greedy insertion and 2-opt improvement.

    This is a deterministic heuristic, not an exact solver. Distances are estimated
    from great-circle coordinates multiplied by the scenario's road_factor.
    """

    def solve(self, scenario: Scenario) -> RoutingPlan:
        if not scenario.stops:
            return RoutingPlan(
                scenario_name=scenario.name,
                routes=(),
                stops_served=0,
                total_waste_kg=0.0,
            )

        maximum_capacity = max(vehicle.capacity_kg for vehicle in scenario.vehicles)
        oversized_stops = [
            stop for stop in scenario.stops if stop.demand_kg > maximum_capacity + _EPSILON
        ]
        if oversized_stops:
            stop = oversized_stops[0]
            raise InfeasibleScenarioError(
                f"Stop '{stop.id}' requires {stop.demand_kg:g} kg, exceeding the largest "
                f"vehicle capacity of {maximum_capacity:g} kg."
            )

        total_demand = sum(stop.demand_kg for stop in scenario.stops)
        total_capacity = sum(vehicle.capacity_kg for vehicle in scenario.vehicles)
        if total_demand > total_capacity + _EPSILON:
            raise InfeasibleScenarioError(
                f"Total collection demand ({total_demand:g} kg) exceeds total fleet capacity "
                f"({total_capacity:g} kg). Add fleet capacity or reduce collection demand."
            )

        coordinates = [scenario.depot, *(stop.coordinate for stop in scenario.stops)]
        matrix = self._distance_matrix(coordinates, scenario.road_factor)
        routes: list[list[int]] = [[] for _ in scenario.vehicles]
        loads = [0.0 for _ in scenario.vehicles]
        service_by_stop = [stop.service_minutes for stop in scenario.stops]

        # Larger and longer-service stops are placed first to reduce avoidable
        # capacity fragmentation. IDs provide a stable tie-breaker.
        stop_order = sorted(
            range(len(scenario.stops)),
            key=lambda index: (
                -scenario.stops[index].demand_kg,
                -scenario.stops[index].service_minutes,
                scenario.stops[index].id,
            ),
        )

        for stop_index in stop_order:
            stop = scenario.stops[stop_index]
            best_choice: tuple[tuple[object, ...], int, int, list[int], float] | None = None

            for vehicle_index, vehicle in enumerate(scenario.vehicles):
                if loads[vehicle_index] + stop.demand_kg > vehicle.capacity_kg + _EPSILON:
                    continue

                current_route = routes[vehicle_index]
                current_distance = self._route_distance(current_route, matrix)
                for position in range(len(current_route) + 1):
                    candidate = [
                        *current_route[:position],
                        stop_index,
                        *current_route[position:],
                    ]
                    candidate_distance = self._route_distance(candidate, matrix)
                    service_minutes = sum(service_by_stop[item] for item in candidate)
                    driving_minutes = candidate_distance / vehicle.average_speed_kmh * 60
                    total_minutes = driving_minutes + service_minutes
                    if (
                        vehicle.max_route_minutes is not None
                        and total_minutes > vehicle.max_route_minutes + _EPSILON
                    ):
                        continue

                    additional_distance = candidate_distance - current_distance
                    score: tuple[object, ...] = (
                        round(additional_distance, 12),
                        0 if current_route else 1,
                        round(total_minutes, 12),
                        vehicle.id,
                        position,
                    )
                    choice = (score, vehicle_index, position, candidate, candidate_distance)
                    if best_choice is None or score < best_choice[0]:
                        best_choice = choice

            if best_choice is None:
                raise InfeasibleScenarioError(
                    f"Stop '{stop.id}' could not be assigned within the available vehicle "
                    "capacity and route-time limits. Increase fleet capacity or route limits, "
                    "or review the scenario inputs."
                )

            _, vehicle_index, _, candidate, _ = best_choice
            routes[vehicle_index] = candidate
            loads[vehicle_index] += stop.demand_kg

        planned_routes: list[PlannedRoute] = []
        for vehicle_index, route in enumerate(routes):
            if not route:
                continue
            vehicle = scenario.vehicles[vehicle_index]
            improved_route = self._two_opt(route, matrix)
            distance = self._route_distance(improved_route, matrix)
            service_minutes = sum(service_by_stop[item] for item in improved_route)
            driving_minutes = distance / vehicle.average_speed_kmh * 60
            planned_routes.append(
                PlannedRoute(
                    vehicle_id=vehicle.id,
                    stop_ids=tuple(scenario.stops[item].id for item in improved_route),
                    distance_km=distance,
                    load_kg=loads[vehicle_index],
                    capacity_kg=vehicle.capacity_kg,
                    driving_minutes=driving_minutes,
                    service_minutes=service_minutes,
                )
            )

        return RoutingPlan(
            scenario_name=scenario.name,
            routes=tuple(planned_routes),
            stops_served=len(scenario.stops),
            total_waste_kg=sum(stop.demand_kg for stop in scenario.stops),
        )

    @staticmethod
    def _distance_matrix(
        coordinates: list[Coordinate], road_factor: float
    ) -> list[list[float]]:
        matrix = [[0.0 for _ in coordinates] for _ in coordinates]
        for left in range(len(coordinates)):
            for right in range(left + 1, len(coordinates)):
                distance = haversine_km(coordinates[left], coordinates[right]) * road_factor
                matrix[left][right] = distance
                matrix[right][left] = distance
        return matrix

    @staticmethod
    def _route_distance(route: list[int], matrix: list[list[float]]) -> float:
        if not route:
            return 0.0
        node_ids = [0, *(item + 1 for item in route), 0]
        return sum(
            matrix[node_ids[index]][node_ids[index + 1]]
            for index in range(len(node_ids) - 1)
        )

    @staticmethod
    def _two_opt(route: list[int], matrix: list[list[float]]) -> list[int]:
        """Apply deterministic first-improvement 2-opt to a symmetric route."""
        result = list(route)
        while True:
            improved = False
            for left in range(len(result) - 1):
                previous_node = 0 if left == 0 else result[left - 1] + 1
                first_node = result[left] + 1
                for right in range(left + 1, len(result)):
                    last_node = result[right] + 1
                    next_node = 0 if right == len(result) - 1 else result[right + 1] + 1
                    old_edges = matrix[previous_node][first_node] + matrix[last_node][next_node]
                    new_edges = matrix[previous_node][last_node] + matrix[first_node][next_node]
                    if new_edges < old_edges - _EPSILON:
                        result[left : right + 1] = reversed(result[left : right + 1])
                        improved = True
                        break
                if improved:
                    break
            if not improved:
                return result
