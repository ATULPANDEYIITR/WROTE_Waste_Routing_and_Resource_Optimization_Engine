"""JSON scenario input helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .errors import ScenarioInputError
from .models import Scenario


def load_scenario(path: str | Path) -> Scenario:
    """Load and validate a UTF-8 JSON scenario file."""
    source = Path(path)
    try:
        raw_text = source.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise ScenarioInputError(f"Cannot read scenario file '{source}': {exc}") from exc

    try:
        payload: Any = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise ScenarioInputError(
            f"Invalid JSON in '{source}' at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc

    return Scenario.from_mapping(payload)
