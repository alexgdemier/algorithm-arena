"""Core fight orchestration engine for Algorithm Arena."""

from __future__ import annotations

import platform
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Callable

from .analyzer import ArenaAnalysis, analyze_results
from .metrics import CellMetrics, measure_cell
from .suites import ArenaSuite
from .voice import INTRO_BANNERS, VICTORY_CALLS, pick_line


@dataclass
class FightReport:
    """Complete structured output of an Algorithm Arena bout."""

    suite_name: str
    description: str
    timestamp_utc: str
    environment: dict[str, str]
    sizes: list[int]
    distributions: list[str]
    contenders: list[str]
    metadata: dict[str, dict[str, str]]
    cells: list[CellMetrics]
    analysis: ArenaAnalysis
    commentary: dict[str, str]
    dry_run: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "suite_name": self.suite_name,
            "description": self.description,
            "timestamp_utc": self.timestamp_utc,
            "environment": self.environment,
            "sizes": self.sizes,
            "distributions": self.distributions,
            "contenders": self.contenders,
            "metadata": self.metadata,
            "cells": [c.to_dict() for c in self.cells],
            "analysis": self.analysis.to_dict(),
            "commentary": self.commentary,
            "dry_run": self.dry_run,
        }


def run_fight(
    suite: ArenaSuite,
    *,
    sizes: list[int] | None = None,
    distributions: list[str] | None = None,
    trials: int = 5,
    warmup: int = 1,
    timeout_sec: float = 10.0,
    memory_limit_kb: float | None = None,
    seed: int = 42,
    dry_run: bool = False,
    progress_cb: Callable[[str], None] | None = None,
) -> FightReport:
    """Execute a complete multi-regime algorithm fight and return a FightReport."""
    active_sizes = sorted(set(sizes or suite.default_sizes))
    active_dists = distributions or list(suite.distributions)
    contender_names = list(suite.contenders.keys())

    env_info = {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "os": f"{platform.system()} {platform.release()}",
        "machine": platform.machine() or "unknown",
        "executable": sys.executable,
    }

    intro = pick_line(INTRO_BANNERS, seed_key=f"{suite.name}:{seed}")

    if dry_run:
        empty_analysis = analyze_results([], contender_names)
        return FightReport(
            suite_name=suite.name,
            description=suite.description,
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            environment=env_info,
            sizes=active_sizes,
            distributions=active_dists,
            contenders=contender_names,
            metadata=suite.metadata,
            cells=[],
            analysis=empty_analysis,
            commentary={"intro": intro, "verdict": "Dry run complete. No algorithms were harmed."},
            dry_run=True,
        )

    cells: list[CellMetrics] = []
    for dist in active_dists:
        for size in active_sizes:
            if progress_cb:
                progress_cb(f"Round [{dist} @ N={size}]...")
            sample_input = suite.generator(size, dist, seed + size)
            expected_output = suite.oracle(sample_input)
            for name, fn in suite.contenders.items():
                cell = measure_cell(
                    name,
                    fn,
                    sample_input,
                    expected_output,
                    size=size,
                    distribution=dist,
                    warmup=warmup,
                    trials=trials,
                    timeout_sec=timeout_sec,
                    memory_limit_kb=memory_limit_kb,
                )
                cells.append(cell)

    analysis = analyze_results(cells, contender_names)
    verdict = (
        pick_line(VICTORY_CALLS, seed_key=f"{suite.name}:{analysis.overall_champion}", winner=analysis.overall_champion)
        if analysis.overall_champion
        else "No contender survived the oracle gate. Everybody back to the whiteboard."
    )

    return FightReport(
        suite_name=suite.name,
        description=suite.description,
        timestamp_utc=datetime.now(timezone.utc).isoformat(),
        environment=env_info,
        sizes=active_sizes,
        distributions=active_dists,
        contenders=contender_names,
        metadata=suite.metadata,
        cells=cells,
        analysis=analysis,
        commentary={"intro": intro, "verdict": verdict},
        dry_run=False,
    )
