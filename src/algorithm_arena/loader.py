"""Load built-in suites, custom Python fight files, and JSON fight configs."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Any

from .suites import SUITES, ArenaSuite


def load_config(config_path: str | Path) -> dict[str, Any]:
    """Load a JSON fight configuration file."""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Config file must contain a JSON object.")
    return data


def load_custom_suite(file_path: str | Path) -> ArenaSuite:
    """Load a custom fight suite from a Python module.

    The module may define either:
    - ``ARENA_SPEC`` dict with keys: ``name``, ``description``, ``contenders``,
      ``generator``, ``oracle``, ``default_sizes``, ``distributions``, optional ``metadata``.
    - Or module-level ``generate_input(size, dist, seed)``, ``oracle(data)``,
      and ``algo_*`` functions.
    """
    path = Path(file_path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"Custom fight file not found: {path}")

    spec = importlib.util.spec_from_file_location(f"arena_custom_{path.stem}", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load Python module from: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    if hasattr(module, "ARENA_SPEC"):
        raw = module.ARENA_SPEC
        return ArenaSuite(
            name=str(raw.get("name", path.stem)),
            description=str(raw.get("description", f"Custom fight from {path.name}")),
            default_sizes=[int(x) for x in raw.get("default_sizes", [50, 200, 1000])],
            distributions=[str(x) for x in raw.get("distributions", ["default"])],
            contenders=dict(raw["contenders"]),
            generator=raw["generator"],
            oracle=raw["oracle"],
            metadata=dict(raw.get("metadata", {})),
        )

    contenders = {
        name[5:]: getattr(module, name)
        for name in dir(module)
        if name.startswith("algo_") and callable(getattr(module, name))
    }
    if len(contenders) < 2:
        raise ValueError(
            f"{path.name} must define ARENA_SPEC or at least two callable `algo_*` functions."
        )
    if not callable(getattr(module, "generate_input", None)):
        raise ValueError(f"{path.name} must define `generate_input(size, dist, seed)`.")
    if not callable(getattr(module, "oracle", None)):
        raise ValueError(f"{path.name} must define `oracle(sample_input)`.")

    return ArenaSuite(
        name=getattr(module, "SUITE_NAME", path.stem),
        description=getattr(module, "SUITE_DESCRIPTION", f"Custom fight from {path.name}"),
        default_sizes=list(getattr(module, "DEFAULT_SIZES", [50, 200, 1000])),
        distributions=list(getattr(module, "DISTRIBUTIONS", ["default"])),
        contenders=contenders,
        generator=module.generate_input,
        oracle=module.oracle,
        metadata=dict(getattr(module, "METADATA", {})),
    )


def resolve_suite(target: str | None = None, file_path: str | None = None) -> ArenaSuite:
    """Resolve a built-in suite name or custom Python fight file."""
    if file_path:
        return load_custom_suite(file_path)
    if target is None:
        return SUITES["sort"]
    if target in SUITES:
        return SUITES[target]
    candidate = Path(target)
    if candidate.exists() and candidate.suffix == ".py":
        return load_custom_suite(candidate)
    available = ", ".join(sorted(SUITES))
    raise ValueError(f"Unknown suite '{target}'. Available suites: {available} (or pass a .py file).")
