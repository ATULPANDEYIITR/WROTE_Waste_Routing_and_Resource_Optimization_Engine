"""Compatibility launcher for running WROTE from a source checkout."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from wrote.cli import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
