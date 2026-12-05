"""Four-axis measurement engine: accuracy, speed, memory, and computational cost."""

from __future__ import annotations

import cProfile
import copy
import io
import math
import pstats
import statistics
import time
import tracemalloc
from dataclasses import asdict, dataclass, field
from typing import Any, Callable


@dataclass
class CellMetrics:
    """Measured telemetry for one contender on one (size, distribution) cell."""

    contender: str
    size: int
    distribution: str
    passed: bool
    accuracy_score: float
    error_message: str = ""
    disqualified: bool = False
    timed_out: bool = False
    trials: int = 0
    median_ms: float = 0.0
    p95_ms: float = 0.0
    min_ms: float = 0.0
    max_ms: float = 0.0
    iqr_ms: float = 0.0
    throughput_per_sec: float = 0.0
    peak_memory_kb: float = 0.0
    cpu_ms: float = 0.0
    function_calls: int = 0
    ops_count: int | None = None
    trial_times_ms: list[float] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    idx = (len(sorted_vals) - 1) * pct
    lo = math.floor(idx)
    hi = math.ceil(idx)
    if lo == hi:
        return sorted_vals[lo]
    frac = idx - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def default_oracle(actual: Any, expected: Any, rtol: float = 1e-6, atol: float = 1e-9) -> tuple[bool, float]:
    """Compare actual output against expected oracle output."""
    if isinstance(expected, float) and isinstance(actual, (int, float)):
        if math.isnan(expected) and math.isnan(actual):
            return True, 1.0
        ok = math.isclose(float(actual), float(expected), rel_tol=rtol, abs_tol=atol)
        return ok, 1.0 if ok else 0.0
    if isinstance(expected, list) and isinstance(actual, list):
        if len(expected) != len(actual):
            return False, 0.0
        if not expected:
            return True, 1.0
        matches = 0
        for a, e in zip(actual, expected):
            ok, _ = default_oracle(a, e, rtol=rtol, atol=atol)
            if ok:
                matches += 1
        score = matches / len(expected)
        return matches == len(expected), score
    ok = actual == expected
    return bool(ok), 1.0 if ok else 0.0


def _clone_input(data: Any) -> Any:
    """Safely clone benchmark input so in-place algorithms cannot corrupt later trials."""
    if isinstance(data, list):
        return data.copy() if all(not isinstance(x, (list, dict, set)) for x in data[:16]) else copy.deepcopy(data)
    if isinstance(data, (tuple, str, int, float, bytes)):
        return data
    return copy.deepcopy(data)


def measure_cell(
    contender_name: str,
    fn: Callable[..., Any],
    sample_input: Any,
    expected_output: Any | None,
    *,
    size: int,
    distribution: str,
    oracle_fn: Callable[[Any, Any], tuple[bool, float]] | None = None,
    warmup: int = 1,
    trials: int = 5,
    timeout_sec: float = 10.0,
    memory_limit_kb: float | None = None,
) -> CellMetrics:
    """Measure accuracy, speed, peak memory, and computational cost for one cell."""
    checker = oracle_fn or default_oracle
    ops_total: int | None = None

    def _invoke(arg: Any) -> Any:
        nonlocal ops_total
        if isinstance(arg, dict) and "__arena_args__" in arg:
            res = fn(*arg["__arena_args__"])
        else:
            res = fn(arg)
        if isinstance(res, dict) and "__arena_result__" in res:
            ops_total = res.get("ops")
            return res["__arena_result__"]
        return res

    # 1. Correctness / Accuracy Gate
    try:
        test_arg = _clone_input(sample_input)
        t_gate_start = time.perf_counter()
        actual = _invoke(test_arg)
        gate_elapsed = time.perf_counter() - t_gate_start
        if gate_elapsed > timeout_sec:
            return CellMetrics(
                contender=contender_name,
                size=size,
                distribution=distribution,
                passed=False,
                accuracy_score=0.0,
                error_message=f"Exceeded timeout ({gate_elapsed:.2f}s > {timeout_sec:.2f}s)",
                disqualified=True,
                timed_out=True,
            )
        if expected_output is not None:
            passed, acc_score = checker(actual, expected_output)
        else:
            passed, acc_score = True, 1.0
        if not passed:
            return CellMetrics(
                contender=contender_name,
                size=size,
                distribution=distribution,
                passed=False,
                accuracy_score=acc_score,
                error_message=f"Oracle mismatch (accuracy={acc_score:.3f})",
                disqualified=True,
            )
    except Exception as exc:  # noqa: BLE001
        return CellMetrics(
            contender=contender_name,
            size=size,
            distribution=distribution,
            passed=False,
            accuracy_score=0.0,
            error_message=f"Raised {type(exc).__name__}: {exc}",
            disqualified=True,
        )

    # 2. Warmup runs
    for _ in range(max(0, warmup)):
        _invoke(_clone_input(sample_input))

    # 3. Timed wall-clock & CPU trials
    trial_times_ms: list[float] = []
    cpu_times_ms: list[float] = []
    for _ in range(max(1, trials)):
        arg = _clone_input(sample_input)
        t0_cpu = time.process_time_ns()
        t0 = time.perf_counter_ns()
        _invoke(arg)
        t1 = time.perf_counter_ns()
        t1_cpu = time.process_time_ns()
        elapsed_ms = (t1 - t0) / 1_000_000.0
        trial_times_ms.append(elapsed_ms)
        cpu_times_ms.append((t1_cpu - t0_cpu) / 1_000_000.0)
        if sum(trial_times_ms) / 1000.0 > timeout_sec:
            return CellMetrics(
                contender=contender_name,
                size=size,
                distribution=distribution,
                passed=False,
                accuracy_score=acc_score,
                error_message=f"Cumulative trials exceeded timeout ({timeout_sec:.2f}s)",
                disqualified=True,
                timed_out=True,
            )

    # 4. Peak Memory measurement (isolated tracemalloc pass)
    tracemalloc.start()
    try:
        mem_arg = _clone_input(sample_input)
        _invoke(mem_arg)
        _, peak_bytes = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    peak_kb = peak_bytes / 1024.0

    if memory_limit_kb is not None and peak_kb > memory_limit_kb:
        return CellMetrics(
            contender=contender_name,
            size=size,
            distribution=distribution,
            passed=False,
            accuracy_score=acc_score,
            error_message=f"Exceeded memory limit ({peak_kb:.1f} KB > {memory_limit_kb:.1f} KB)",
            disqualified=True,
            peak_memory_kb=peak_kb,
        )

    # 5. Computational Cost (cProfile function call count)
    profiler = cProfile.Profile()
    prof_arg = _clone_input(sample_input)
    profiler.enable()
    _invoke(prof_arg)
    profiler.disable()
    stats_buf = io.StringIO()
    ps = pstats.Stats(profiler, stream=stats_buf)
    total_calls = getattr(ps, "total_calls", 0)

    sorted_t = sorted(trial_times_ms)
    median_ms = statistics.median(sorted_t)
    p95_ms = _percentile(sorted_t, 0.95)
    q75 = _percentile(sorted_t, 0.75)
    q25 = _percentile(sorted_t, 0.25)
    throughput = (size / (median_ms / 1000.0)) if median_ms > 0 else float(size) * 1_000_000.0

    return CellMetrics(
        contender=contender_name,
        size=size,
        distribution=distribution,
        passed=True,
        accuracy_score=acc_score,
        trials=len(trial_times_ms),
        median_ms=round(median_ms, 4),
        p95_ms=round(p95_ms, 4),
        min_ms=round(sorted_t[0], 4),
        max_ms=round(sorted_t[-1], 4),
        iqr_ms=round(q75 - q25, 4),
        throughput_per_sec=round(throughput, 1),
        peak_memory_kb=round(peak_kb, 3),
        cpu_ms=round(statistics.median(cpu_times_ms), 4),
        function_calls=int(total_calls),
        ops_count=ops_total,
        trial_times_ms=[round(x, 4) for x in trial_times_ms],
    )
