# Project plan

## Purpose

WROTE (Waste Routing and Resource Optimization Engine) creates practical collection-route plans for a fleet of waste collection vehicles. The initial release focuses on validated scenario input, capacity-constrained stop assignment, estimated travel distance, service time, route-duration constraints, and repeatable local route construction.

## Definition of done

- [x] A documented JSON input contract validates coordinates, vehicle capacity, service time, identifiers, and route limits.
- [x] Every collection stop is assigned exactly once or the engine returns a clear infeasibility error.
- [x] Vehicle capacity and optional maximum route duration are enforced.
- [x] Distance estimates and heuristic limitations are described without claiming live road-network routing or global optimality.
- [x] The CLI supports standard output, compact JSON, and safe file output.
- [x] Unit and CLI integration tests cover valid, invalid, empty, and infeasible scenarios.
- [x] README, changelog, environment example, ignore rules, and progress log are included.
- [x] CI passes on Python 3.11, 3.12, and 3.13, including linting, tests, bytecode compilation, package build, and the example smoke test (GitHub Actions run #2).
- [x] A clean GitHub Actions checkout is installed, built, tested, and run using the documented setup and CLI commands on Python 3.11, 3.12, and 3.13. A local clone remains unavailable because this container cannot resolve `github.com`.
- [x] Implementation and documentation are committed directly to the default branch.
- [x] The `backup-before-agent` tag points to the original baseline commit and `v0.1.0` points to the verified implementation commit. Both remote refs were read back and checked.
- [ ] Dispatch interoperability: CSV manifests, GeoJSON route/stop features, and early fleet-capacity diagnostics are merged and verified on Python 3.11, 3.12, and 3.13.

## Prioritized milestones

1. **M1 - Core engine:** validated models, Haversine distance estimates, feasible vehicle assignment, and route improvement.
2. **M2 - User interface:** JSON loading, CLI output, safe file writing, and representative example scenario.
3. **M3 - Quality:** regression tests, input/error coverage, lint configuration, and CI workflow.
4. **M4 - Delivery:** setup/usage/architecture/troubleshooting documentation, changelog, environment example, progress tracking, and default-branch commits.
5. **M5 - Dispatch interoperability:** CSV manifests, GeoJSON route/stop features, and early fleet-capacity diagnostics.

## Scope and assumptions

- Python 3.11 or newer is the supported runtime.
- The first version is an offline planning tool with no external map, database, routing-service, or runtime dependency.
- Great-circle distance multiplied by `road_factor` is a transparent estimate, not actual road-network distance.
- The routing method is a deterministic heuristic, not a proof of global optimality.
- Live traffic, time windows, vehicle emissions, multi-compartment loads, and live fleet tracking are outside this initial release.
- Operational dispatch requires human review and validation against real road, vehicle, and collection constraints.
