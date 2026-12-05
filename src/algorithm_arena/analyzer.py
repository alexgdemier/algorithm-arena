"""Regime, crossover, scaling, and Pareto analyzer for Algorithm Arena."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from typing import Any

from .metrics import CellMetrics


@dataclass
class ContenderSummary:
    name: str
    passed_cells: int
    total_cells: int
    disqualified: bool
    avg_accuracy: float
    mean_median_ms: float | None
    mean_peak_memory_kb: float | None
    mean_cpu_ms: float | None
    mean_calls: float | None
    speed_wins: int
    memory_wins: int
    cost_wins: int
    scaling_exponent: float | None
    empirical_complexity: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RegimeWinner:
    size: int
    distribution: str
    speed_winner: str | None
    speed_ms: float | None
    memory_winner: str | None
    memory_kb: float | None
    cost_winner: str | None
    cost_calls: int | None
    runner_up: str | None
    speedup_vs_runner_up: float | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class CrossoverPoint:
    distribution: str
    small_winner: str
    large_winner: str
    before_size: int
    after_size: int
    note: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ArenaAnalysis:
    overall_champion: str | None
    pareto_frontier: list[str]
    contender_summaries: list[ContenderSummary]
    regime_winners: list[RegimeWinner]
    crossovers: list[CrossoverPoint]
    best_by_distribution: dict[str, str]
    hybrid_recommendations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "overall_champion": self.overall_champion,
            "pareto_frontier": self.pareto_frontier,
            "contender_summaries": [c.to_dict() for c in self.contender_summaries],
            "regime_winners": [r.to_dict() for r in self.regime_winners],
            "crossovers": [x.to_dict() for x in self.crossovers],
            "best_by_distribution": self.best_by_distribution,
            "hybrid_recommendations": self.hybrid_recommendations,
        }


def _classify_exponent(exp: float | None) -> str:
    if exp is None:
        return "N/A"
    if exp < 0.25:
        return "~O(1) / O(log n)"
    if exp < 0.85:
        return "~O(sqrt(n))"
    if exp < 1.18:
        return "~O(n)"
    if exp < 1.55:
        return "~O(n log n)"
    if exp < 2.35:
        return "~O(n^2)"
    return f"~O(n^{exp:.1f})"


def _estimate_scaling_exponent(cells: list[CellMetrics]) -> float | None:
    """Estimate scaling exponent b in T ~ N^b across sizes for passing cells."""
    by_size: dict[int, list[float]] = {}
    for c in cells:
        if c.passed and c.median_ms > 0:
            by_size.setdefault(c.size, []).append(c.median_ms)
    if len(by_size) < 2:
        return None
    sizes = sorted(by_size)
    xs = [math.log(s) for s in sizes]
    ys = [math.log(sum(by_size[s]) / len(by_size[s])) for s in sizes]
    x_mean = sum(xs) / len(xs)
    y_mean = sum(ys) / len(ys)
    denom = sum((x - x_mean) ** 2 for x in xs)
    if denom == 0:
        return None
    slope = sum((x - x_mean) * (y - y_mean) for x, y in zip(xs, ys)) / denom
    return round(max(0.0, slope), 2)


def analyze_results(cells: list[CellMetrics], contender_names: list[str]) -> ArenaAnalysis:
    """Analyze fight telemetry to find winners per regime, crossovers, and Pareto front."""
    # Group cells by (size, distribution)
    regimes: dict[tuple[int, str], list[CellMetrics]] = {}
    for cell in cells:
        regimes.setdefault((cell.size, cell.distribution), []).append(cell)

    speed_wins = {name: 0 for name in contender_names}
    memory_wins = {name: 0 for name in contender_names}
    cost_wins = {name: 0 for name in contender_names}
    regime_winners: list[RegimeWinner] = []

    for (size, dist) in sorted(regimes.keys(), key=lambda k: (k[1], k[0])):
        passing = [c for c in regimes[(size, dist)] if c.passed]
        if not passing:
            regime_winners.append(
                RegimeWinner(
                    size=size,
                    distribution=dist,
                    speed_winner=None,
                    speed_ms=None,
                    memory_winner=None,
                    memory_kb=None,
                    cost_winner=None,
                    cost_calls=None,
                    runner_up=None,
                    speedup_vs_runner_up=None,
                )
            )
            continue

        by_speed = sorted(passing, key=lambda c: c.median_ms)
        by_mem = sorted(passing, key=lambda c: (c.peak_memory_kb, c.median_ms))
        by_cost = sorted(
            passing,
            key=lambda c: (
                c.ops_count if c.ops_count is not None else c.function_calls,
                c.cpu_ms,
                c.median_ms,
            ),
        )

        sw = by_speed[0]
        mw = by_mem[0]
        cw = by_cost[0]
        speed_wins[sw.contender] += 1
        memory_wins[mw.contender] += 1
        cost_wins[cw.contender] += 1

        runner_up = by_speed[1].contender if len(by_speed) > 1 else None
        speedup = (
            round(by_speed[1].median_ms / sw.median_ms, 2)
            if len(by_speed) > 1 and sw.median_ms > 0
            else None
        )

        regime_winners.append(
            RegimeWinner(
                size=size,
                distribution=dist,
                speed_winner=sw.contender,
                speed_ms=sw.median_ms,
                memory_winner=mw.contender,
                memory_kb=mw.peak_memory_kb,
                cost_winner=cw.contender,
                cost_calls=cw.ops_count if cw.ops_count is not None else cw.function_calls,
                runner_up=runner_up,
                speedup_vs_runner_up=speedup,
            )
        )

    # Contender summaries
    summaries: list[ContenderSummary] = []
    for name in contender_names:
        mine = [c for c in cells if c.contender == name]
        passing = [c for c in mine if c.passed]
        total = len(mine)
        avg_acc = sum(c.accuracy_score for c in mine) / total if total else 0.0
        exp = _estimate_scaling_exponent(passing)
        summaries.append(
            ContenderSummary(
                name=name,
                passed_cells=len(passing),
                total_cells=total,
                disqualified=len(passing) < total,
                avg_accuracy=round(avg_acc, 4),
                mean_median_ms=round(sum(c.median_ms for c in passing) / len(passing), 4) if passing else None,
                mean_peak_memory_kb=round(sum(c.peak_memory_kb for c in passing) / len(passing), 3) if passing else None,
                mean_cpu_ms=round(sum(c.cpu_ms for c in passing) / len(passing), 4) if passing else None,
                mean_calls=round(sum(c.function_calls for c in passing) / len(passing), 1) if passing else None,
                speed_wins=speed_wins[name],
                memory_wins=memory_wins[name],
                cost_wins=cost_wins[name],
                scaling_exponent=exp,
                empirical_complexity=_classify_exponent(exp),
            )
        )

    # Sort summaries: fully passing first, then most speed_wins, then lowest mean_median_ms
    summaries.sort(
        key=lambda s: (
            s.disqualified,
            -s.speed_wins,
            s.mean_median_ms if s.mean_median_ms is not None else float("inf"),
        )
    )

    fully_passing = [s for s in summaries if not s.disqualified and s.passed_cells > 0]
    overall_champion = fully_passing[0].name if fully_passing else (summaries[0].name if summaries else None)

    # Pareto frontier across (mean_median_ms, mean_peak_memory_kb, mean_calls)
    pareto: list[str] = []
    for a in fully_passing:
        dominated = False
        for b in fully_passing:
            if a.name == b.name:
                continue
            b_le_a = (
                (b.mean_median_ms or 0.0) <= (a.mean_median_ms or 0.0)
                and (b.mean_peak_memory_kb or 0.0) <= (a.mean_peak_memory_kb or 0.0)
                and (b.mean_calls or 0.0) <= (a.mean_calls or 0.0)
            )
            b_lt_a = (
                (b.mean_median_ms or 0.0) < (a.mean_median_ms or 0.0)
                or (b.mean_peak_memory_kb or 0.0) < (a.mean_peak_memory_kb or 0.0)
                or (b.mean_calls or 0.0) < (a.mean_calls or 0.0)
            )
            if b_le_a and b_lt_a:
                dominated = True
                break
        if not dominated:
            pareto.append(a.name)

    # Crossover detection per distribution
    crossovers: list[CrossoverPoint] = []
    by_dist: dict[str, list[RegimeWinner]] = {}
    for rw in regime_winners:
        by_dist.setdefault(rw.distribution, []).append(rw)

    best_by_dist: dict[str, str] = {}
    hybrid_recs: list[str] = []

    for dist, rws in sorted(by_dist.items()):
        rws_sorted = sorted(rws, key=lambda r: r.size)
        win_counts: dict[str, int] = {}
        for r in rws_sorted:
            if r.speed_winner:
                win_counts[r.speed_winner] = win_counts.get(r.speed_winner, 0) + 1
        if win_counts:
            best_by_dist[dist] = max(win_counts.items(), key=lambda kv: kv[1])[0]

        for idx in range(len(rws_sorted) - 1):
            r1, r2 = rws_sorted[idx], rws_sorted[idx + 1]
            if r1.speed_winner and r2.speed_winner and r1.speed_winner != r2.speed_winner:
                note = (
                    f"In '{dist}', {r1.speed_winner} leads at N={r1.size}, "
                    f"but {r2.speed_winner} takes over by N={r2.size}."
                )
                crossovers.append(
                    CrossoverPoint(
                        distribution=dist,
                        small_winner=r1.speed_winner,
                        large_winner=r2.speed_winner,
                        before_size=r1.size,
                        after_size=r2.size,
                        note=note,
                    )
                )
                hybrid_recs.append(
                    f"For '{dist}': use {r1.speed_winner} when N <= {r1.size}; switch to {r2.speed_winner} at N >= {r2.size}."
                )

    if not hybrid_recs and overall_champion:
        hybrid_recs.append(f"{overall_champion} dominates across all tested regimes; no hybrid switch needed.")

    return ArenaAnalysis(
        overall_champion=overall_champion,
        pareto_frontier=pareto,
        contender_summaries=summaries,
        regime_winners=regime_winners,
        crossovers=crossovers,
        best_by_distribution=best_by_dist,
        hybrid_recommendations=hybrid_recs,
    )
