"""Command-line interface for Algorithm Arena (/arena)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from . import __version__
from .engine import run_fight
from .hosts import install_host
from .loader import load_config, resolve_suite
from .reporter import render_report
from .suites import SUITES
from .voice import TAGLINE

INIT_PY_TEMPLATE = '''"""Custom Algorithm Arena fight template."""

import random

SUITE_NAME = "{name}"
SUITE_DESCRIPTION = "Custom algorithm fight — replace contenders, generator, and oracle."
DEFAULT_SIZES = [50, 250, 1000]
DISTRIBUTIONS = ["random", "nearly_sorted"]


def generate_input(size: int, dist: str, seed: int) -> list[int]:
    rng = random.Random(seed)
    if dist == "nearly_sorted":
        arr = list(range(size))
        if size >= 2:
            arr[0], arr[-1] = arr[-1], arr[0]
        return arr
    return [rng.randint(0, size * 5) for _ in range(size)]


def oracle(sample_input: list[int]) -> list[int]:
    return sorted(sample_input)


def algo_builtin_sorted(arr: list[int]) -> list[int]:
    return sorted(arr)


def algo_insertion_sort(arr: list[int]) -> list[int]:
    a = arr.copy()
    for i in range(1, len(a)):
        key = a[i]
        j = i - 1
        while j >= 0 and a[j] > key:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = key
    return a
'''


def _parse_csv_ints(raw: str | None) -> list[int] | None:
    if not raw:
        return None
    return [int(part.strip()) for part in raw.split(",") if part.strip()]


def _parse_csv_strs(raw: str | None) -> list[str] | None:
    if not raw:
        return None
    return [part.strip() for part in raw.split(",") if part.strip()]


def _write_or_print(content: str, output_path: str | None) -> None:
    if output_path:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(content, encoding="utf-8")
        print(f"Report written to {out}")
    else:
        print(content)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="arena",
        description=f"Algorithm Arena — {TAGLINE}",
    )
    parser.add_argument("--version", action="version", version=f"algorithm-arena {__version__}")

    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    # fight
    p_fight = sub.add_parser("fight", help="Pit algorithms against each other on a suite or custom file")
    p_fight.add_argument("suite", nargs="?", default=None, help="Built-in suite name or path to a .py fight file")
    p_fight.add_argument("--file", dest="file_path", default=None, help="Path to a custom Python fight file")
    p_fight.add_argument("--config", default=None, help="JSON config file overriding fight parameters")
    p_fight.add_argument("--sizes", default=None, help="Comma-separated input sizes, e.g. 20,100,500")
    p_fight.add_argument("--distributions", default=None, help="Comma-separated input distributions")
    p_fight.add_argument("--trials", type=int, default=5, help="Measured trials per cell (default: 5)")
    p_fight.add_argument("--warmup", type=int, default=1, help="Warmup runs per cell (default: 1)")
    p_fight.add_argument("--timeout", type=float, default=10.0, help="Timeout in seconds per cell (default: 10.0)")
    p_fight.add_argument("--memory-limit", type=float, default=None, help="Optional peak memory cap in KB")
    p_fight.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed (default: 42)")
    p_fight.add_argument("--format", default="text", choices=["text", "json", "markdown", "html"], help="Output format")
    p_fight.add_argument("--output", default=None, help="Write report to file instead of stdout")
    p_fight.add_argument("--verbose", action="store_true", help="Print per-round progress and raw cell telemetry")
    p_fight.add_argument("--dry-run", action="store_true", help="Validate fight card without running benchmarks")

    # list
    sub.add_parser("list", help="List built-in problem suites and contenders")

    # demo
    p_demo = sub.add_parser("demo", help="Run a fast offline showcase bout on the 'sort' suite")
    p_demo.add_argument("--format", default="text", choices=["text", "json", "markdown", "html"], help="Output format")
    p_demo.add_argument("--output", default=None, help="Write demo report to file")
    p_demo.add_argument("--verbose", action="store_true", help="Show raw cell telemetry")

    # init
    p_init = sub.add_parser("init", help="Scaffold a custom fight template (arena_fight.py + arena.json)")
    p_init.add_argument("directory", nargs="?", default=".", help="Target directory (default: current directory)")
    p_init.add_argument("--name", default="custom_bout", help="Suite name for the scaffold")
    p_init.add_argument("--dry-run", action="store_true", help="Preview files without writing")

    # install-host
    p_host = sub.add_parser("install-host", help="Install the portable /arena skill into an agent workspace")
    p_host.add_argument("host", choices=["claude", "antigravity", "codex", "cursor"], help="Target AI host")
    p_host.add_argument("--workspace", default=".", help="Target workspace directory")

    return parser


def _handle_fight(args: argparse.Namespace) -> int:
    cfg: dict[str, object] = {}
    if args.config:
        cfg = load_config(args.config)

    target_suite = args.suite or cfg.get("suite")
    file_path = args.file_path or cfg.get("file")
    suite = resolve_suite(
        str(target_suite) if target_suite is not None else None,
        str(file_path) if file_path is not None else None,
    )

    sizes = _parse_csv_ints(args.sizes) or ([int(x) for x in cfg["sizes"]] if "sizes" in cfg else None)
    dists = _parse_csv_strs(args.distributions) or (
        [str(x) for x in cfg["distributions"]] if "distributions" in cfg else None
    )
    trials = int(cfg.get("trials", args.trials))
    warmup = int(cfg.get("warmup", args.warmup))
    timeout = float(cfg.get("timeout", args.timeout))
    mem_limit = float(cfg["memory_limit"]) if "memory_limit" in cfg else args.memory_limit
    seed = int(cfg.get("seed", args.seed))
    fmt = str(cfg.get("format", args.format))
    out_path = args.output or (str(cfg["output"]) if "output" in cfg else None)

    progress_cb = (lambda msg: print(msg, file=sys.stderr)) if args.verbose else None
    report = run_fight(
        suite,
        sizes=sizes,
        distributions=dists,
        trials=trials,
        warmup=warmup,
        timeout_sec=timeout,
        memory_limit_kb=mem_limit,
        seed=seed,
        dry_run=args.dry_run,
        progress_cb=progress_cb,
    )
    rendered = render_report(report, fmt=fmt, verbose=args.verbose)
    _write_or_print(rendered, out_path)
    return 0


def _handle_list() -> int:
    print("Built-in Algorithm Arena Suites:")
    print("-" * 60)
    for name, suite in sorted(SUITES.items()):
        contenders = ", ".join(suite.contenders.keys())
        dists = ", ".join(suite.distributions)
        print(f"  {name:<15} {suite.description}")
        print(f"    Contenders : {contenders}")
        print(f"    Regimes    : {dists} (default N={suite.default_sizes})")
    return 0


def _handle_demo(args: argparse.Namespace) -> int:
    suite = SUITES["sort"]
    report = run_fight(
        suite,
        sizes=[20, 150, 800],
        distributions=["random", "nearly_sorted", "reversed"],
        trials=5,
        warmup=1,
        seed=42,
    )
    rendered = render_report(report, fmt=args.format, verbose=args.verbose)
    _write_or_print(rendered, args.output)
    return 0


def _handle_init(args: argparse.Namespace) -> int:
    target_dir = Path(args.directory).resolve()
    py_path = target_dir / "arena_fight.py"
    cfg_path = target_dir / "arena.json"
    cfg_payload = json.dumps(
        {
            "file": "arena_fight.py",
            "sizes": [50, 250, 1000],
            "distributions": ["random", "nearly_sorted"],
            "trials": 5,
            "warmup": 1,
            "format": "text",
        },
        indent=2,
    )
    if args.dry_run:
        print(f"[DRY RUN] Would create:\n  - {py_path}\n  - {cfg_path}")
        return 0
    target_dir.mkdir(parents=True, exist_ok=True)
    py_path.write_text(INIT_PY_TEMPLATE.format(name=args.name), encoding="utf-8")
    cfg_path.write_text(cfg_payload + "\n", encoding="utf-8")
    print(f"Created custom fight scaffold:\n  - {py_path}\n  - {cfg_path}")
    print("Run: python arena.py fight --config arena.json")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 0

    try:
        if args.command == "fight":
            return _handle_fight(args)
        if args.command == "list":
            return _handle_list()
        if args.command == "demo":
            return _handle_demo(args)
        if args.command == "init":
            return _handle_init(args)
        if args.command == "install-host":
            dest = install_host(args.host, args.workspace)
            print(f"Installed /arena skill for {args.host} at: {dest}")
            return 0
    except Exception as exc:  # noqa: BLE001
        print(f"Arena Error: {exc}", file=sys.stderr)
        return 2
    return 0
