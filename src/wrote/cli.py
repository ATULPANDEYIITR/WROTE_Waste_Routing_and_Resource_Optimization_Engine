"""Command-line interface for WROTE."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

from . import __version__
from .engine import WasteRoutingEngine
from .errors import WroteError
from .exports import export_csv, export_geojson
from .io import load_scenario


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wrote",
        description="Plan capacity-constrained waste collection routes from a JSON scenario.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    solve_parser = commands.add_parser("solve", help="build a collection route plan")
    solve_parser.add_argument("scenario", help="path to the scenario JSON file")
    solve_parser.add_argument(
        "--output", "-o", help="write the plan to this file instead of standard output"
    )
    solve_parser.add_argument(
        "--format",
        dest="output_format",
        choices=("json", "csv", "geojson"),
        default="json",
        help="output format: JSON plan, CSV dispatch manifest, or GIS-ready GeoJSON",
    )
    solve_parser.add_argument(
        "--compact",
        action="store_true",
        help="write compact JSON or GeoJSON without indentation",
    )
    return parser


def _atomic_write(path: Path, content: str) -> None:
    parent = path.parent if str(path.parent) else Path(".")
    if not parent.is_dir():
        raise OSError(f"output directory does not exist: {parent}")

    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            temporary_file.write(content)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())
        os.replace(temporary_path, path)
    except OSError:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
        raise


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        scenario_path = Path(args.scenario)
        if args.output:
            output_path = Path(args.output)
            if scenario_path.resolve() == output_path.resolve():
                raise WroteError("output path must differ from the input scenario path.")

        if args.compact and args.output_format == "csv":
            raise WroteError("--compact is supported only with JSON and GeoJSON output.")

        scenario = load_scenario(scenario_path)
        plan = WasteRoutingEngine().solve(scenario)
        if args.output_format == "csv":
            serialized = export_csv(scenario, plan)
        elif args.output_format == "geojson":
            indent = None if args.compact else 2
            serialized = export_geojson(scenario, plan, indent=indent)
        else:
            indent = None if args.compact else 2
            serialized = json.dumps(plan.to_dict(), indent=indent, sort_keys=True) + "\n"

        if args.output:
            _atomic_write(Path(args.output), serialized)
            print(f"Route plan written to {args.output}")
        else:
            sys.stdout.write(serialized)
        return 0
    except (WroteError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
