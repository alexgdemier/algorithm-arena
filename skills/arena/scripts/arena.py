#!/usr/bin/env python3
"""Portable skill launcher for Algorithm Arena (/arena)."""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CANDIDATES = [
    HERE,
    HERE.parents[2] / "src",
]
for path in CANDIDATES:
    if (path / "algorithm_arena").is_dir() and str(path) not in sys.path:
        sys.path.insert(0, str(path))

from algorithm_arena.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
