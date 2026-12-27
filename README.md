# WROTE - Waste Routing and Resource Optimization Engine

WROTE is an offline Python application that creates capacity-constrained waste collection routes from a JSON scenario. It assigns collection stops to a fleet, estimates distance and service time, and writes a machine-readable route plan.

The first release is designed as a transparent planning baseline. It does not connect to live maps, traffic feeds, vehicle trackers, or municipal systems.

## Features

- Validates depot and collection-stop coordinates, unique identifiers, waste demand, vehicle capacity, average speed, service time, and optional route-duration limits.
- Assigns every collection stop exactly once or returns an explicit infeasibility error.
- Supports fleets with different vehicle capacities and average speeds.
- Checks oversized stops and combined fleet capacity before route construction.
- Builds routes with deterministic greedy insertion and improves each route with 2-opt.
- Estimates travel distance using the Haversine great-circle formula multiplied by a configurable road factor.
- Provides a CLI that writes JSON to standard output or atomically to a file.
- Runs without runtime third-party dependencies.

## Requirements

- Python 3.11 or newer.
- No API key, database, map provider, or environment variable is required.

## Installation

From the repository root:

```bash
python -m venv .venv
```

Activate the environment, then install the package:

```bash
# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate

python -m pip install --upgrade pip
python -m pip install .
```

For development and tests:

```bash
python -m pip install -e ".[dev]"
```

## Quick start

Generate a plan from the included example:

```bash
wrote solve examples/basic_scenario.json
```

Write the JSON plan to a file:

```bash
wrote solve examples/basic_scenario.json --output route-plan.json
```

Export a spreadsheet-friendly stop manifest:

```bash
wrote solve examples/basic_scenario.json --format csv --output dispatch.csv
```

Export routes and collection stops for GIS software:

```bash
wrote solve examples/basic_scenario.json --format geojson --output routes.geojson
```

The same CLI is available without installing the console script:

```bash
python -m wrote solve examples/basic_scenario.json
```

Or use the source-checkout launcher:

```bash
python main.py solve examples/basic_scenario.json
```

The command returns exit code `0` when a plan is produced and `2` for invalid input, unreadable files, or an infeasible fleet assignment. Error details are written to standard error. Use `--format json|csv|geojson` to select the output, `--compact` for compact JSON or GeoJSON, and `--version` to display the installed version.

## Scenario input

Input is UTF-8 JSON. The top-level fields are:

| Field | Required | Description |
| --- | --- | --- |
| `name` | No | Human-readable scenario name. |
| `depot` | Yes | Object containing `latitude` and `longitude`. |
| `vehicles` | Yes | Non-empty array of vehicles. |
| `stops` | Yes | Array of collection stops; it may be empty. |
| `road_factor` | No | Distance multiplier, at least `1.0`; defaults to `1.25`. |

Each vehicle has a unique non-empty `id`, positive `capacity_kg`, optional positive `average_speed_kmh` (default `25`), and optional positive `max_route_minutes`.

Each stop has a unique non-empty `id`, `latitude`, `longitude`, positive `demand_kg`, and optional non-negative `service_minutes` (default `0`). Latitude must be between -90 and 90 degrees. Longitude must be between -180 and 180 degrees. Numeric values must be finite; booleans and numeric strings are rejected.

See [`examples/basic_scenario.json`](examples/basic_scenario.json) for a complete scenario.

## Output formats

### JSON

The default JSON output contains the scenario name, algorithm and distance-model identifiers, a fleet summary, and one entry per used vehicle. Each route includes its ordered stop IDs, estimated kilometres, load, capacity utilization, driving minutes, service minutes, and total vehicle minutes.

### CSV

CSV output contains one row per assigned collection stop. Each row includes route number, vehicle, stop sequence, stop coordinates, waste demand, service duration, and route-level distance, load, capacity, utilization, and time totals. A header is emitted even for an empty scenario.

### GeoJSON

GeoJSON output is a standard `FeatureCollection` containing a depot-to-depot `LineString` for each used vehicle and one `Point` feature for each assigned collection stop. Coordinates use GeoJSON order: longitude, then latitude. Route and stop attributes are stored in feature properties for GIS filtering and inspection.

`total_vehicle_minutes` is the sum of each vehicle's driving and service time. It is fleet work time, not elapsed wall-clock time for parallel vehicles.

## Routing method and limitations

WROTE uses a deterministic constructive heuristic:

1. Reject stops that exceed the largest single-vehicle capacity.
2. Check whether combined fleet capacity can cover total collection demand.
3. Sort stops by descending waste demand and service time, with stop ID as a stable tie-breaker.
4. Insert each stop at the feasible position and vehicle with the lowest additional estimated distance.
5. Reject an insertion that exceeds vehicle capacity or its optional route-duration limit.
6. Apply first-improvement 2-opt to reduce the distance of each completed route.

The preflight checks catch oversized stops and insufficient aggregate capacity, but they do not prove that a complete assignment exists. The heuristic is reproducible, but it is not an exact vehicle-routing solver and does not guarantee a globally minimum-distance solution. A greedy assignment can still report infeasibility even when a different global assignment might exist; such cases should be reviewed with a stronger solver before operational use.

Distances are Haversine great-circle distances multiplied by `road_factor`. This is a rough road-distance estimate, not a road-network route. It does not account for actual roads, one-way streets, bridges, restricted zones, terrain, live traffic, or vehicle-specific access limits. Validate routes against an authoritative road network before dispatching vehicles.

## Configuration

The application currently has no environment-based configuration. `.env.example` is included to make that explicit. All scenario-specific settings are supplied in the JSON input file.

## Architecture

```text
src/wrote/
  models.py   JSON-domain validation and immutable scenario models
  engine.py   distance matrix, fleet feasibility, insertion, and 2-opt improvement
  exports.py  CSV dispatch manifest and GeoJSON GIS exports
  io.py       UTF-8 JSON scenario loading
  cli.py      command parsing, error handling, and atomic output
  errors.py   expected application exceptions
```

The routing engine is separated from file I/O and the CLI so it can be imported and called directly from another Python application.

## Tests and quality checks

Run the full standard-library test suite:

```bash
python -m unittest discover -s tests -v
```

Run linting and build checks after installing development dependencies:

```bash
ruff check src tests
python -m compileall -q src tests
python -m build
```

GitHub Actions runs linting, tests, bytecode compilation, package building, and the example-scenario smoke test on Python 3.11, 3.12, and 3.13 for pushes and pull requests targeting `main`.

## Deployment

WROTE is a local command-line planning package and has no hosted service to deploy. Install it in the environment that runs planning jobs, provide a validated scenario JSON file, and archive the generated route-plan JSON with the operational record. No cloud account or paid service is required.

## Troubleshooting

- **`Invalid JSON`**: check commas, quotation marks, and trailing commas in the scenario file.
- **`latitude` or `longitude` validation error**: use decimal degrees within the documented ranges.
- **`could not be assigned`**: check vehicle payload capacities and route-duration limits. A greedy heuristic may fail to find an assignment that a global solver could find.
- **`Cannot read scenario file`**: check the path and file permissions; paths are resolved from the current working directory.
- **`output path must differ`**: choose a separate output filename so the input scenario is not overwritten.

## Security and operational use

WROTE reads only the scenario file supplied on the command line and writes only the requested output file. It does not make network requests or execute input-provided code. Treat scenario data and generated route plans according to the organization's data-handling requirements. This initial release is a planning aid; operational dispatch requires human review and validation against real road, vehicle, and collection constraints.
