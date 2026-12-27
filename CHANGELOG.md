# Changelog

All notable project changes are recorded here.

## [Unreleased]

- Add CSV dispatch manifests with ordered stop and route metrics.
- Add GeoJSON route lines and sequenced collection-stop points for GIS tools.
- Add early single-vehicle and total-fleet capacity feasibility checks.
- Reject numeric values that overflow during floating-point conversion.
- Expand automated coverage for exports, fleet totals, and numeric validation.

## [0.1.0] - 2026-12-22

- Replaced initialization-only files with a usable Python waste collection routing engine.
- Added validated JSON scenarios, capacity and route-duration constraints, deterministic greedy insertion, and 2-opt route improvement.
- Added a command-line interface, example scenario, automated tests, and GitHub Actions quality checks.
- Documented the distance-estimation model and its operational limitations.
