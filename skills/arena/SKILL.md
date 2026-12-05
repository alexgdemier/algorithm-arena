---
name: arena
description: "Algorithm Arena (/arena) — Let algorithms fight. Let the evidence decide. Implements multiple competing algorithms for a problem, benchmarks them across accuracy, speed, peak memory, and computational cost over multiple input sizes and distributions, detects crossover points and Pareto frontiers, and identifies where each algorithm performs best. Use whenever the user invokes /arena, asks to compare algorithms, benchmark competing approaches, find complexity crossovers, or choose the fastest/lowest-memory implementation."
metadata:
  version: 1.0.0
  alias: arena
  repository: https://github.com/himanshu5trpth/algorithm-arena
---

# Algorithm Arena (`/arena`)

*Let algorithms fight. Let the evidence decide.*

`/arena` stops guessing and lets empirical evidence pick the right algorithm. Given a problem (or a built-in suite), it implements or loads multiple contenders, verifies every contender against a correctness oracle, measures **Accuracy**, **Speed**, **Peak Memory**, and **Computational Cost** across input sizes and distributions, and identifies **where each algorithm performs best**.

## When to Use `/arena`

- When choosing between 2+ algorithms, data structures, or heuristics for a real workload.
- When you suspect an `O(n log n)` algorithm beats `O(n^2)` only above a certain input size `N`.
- When you need proof of memory vs. speed trade-offs across random, sorted, skewed, or adversarial inputs.
- When optimizing hot functions and you want a verified before/after fight card.

## Standard Agent Workflow

1. **Check built-in suites or scaffold a custom bout**:
   - Run `python arena.py list` to inspect built-in suites (`sort`, `search`, `string-match`, `shortest-path`, `dedup`).
   - For a custom problem, run `python arena.py init .` (or write a Python file defining `generate_input(size, dist, seed)`, `oracle(sample_input)`, and 2+ `algo_*` functions).
2. **Implement distinct contenders**:
   - Avoid trivial variations of the same idea. Pit genuinely different algorithmic families (e.g., brute-force baseline, divide-and-conquer, hash-indexed, dynamic programming, greedy/heuristic, stdlib C-accelerated).
3. **Preview the fight card (`--dry-run`)**:
   - Run `python arena.py fight <target> --dry-run` to confirm sizes, distributions, and contenders.
4. **Run the multi-regime fight**:
   - Run `python arena.py fight <target> --sizes 50,250,1000 --trials 5 --format text` (or `--format html --output arena-report.html` for interactive charts).
5. **Deliver the Regime Verdict**:
   - State which contenders passed the oracle gate (and which were disqualified).
   - Report the **Regime Winner Matrix**, **Crossover Points**, **Pareto Frontier**, and concrete **Hybrid Dispatch** rules.

## Fairness & Safety Rules

- Never benchmark without an oracle or correctness check: fast wrong answers are disqualified (`DQ`).
- Always run warmup iterations (`--warmup 1` or higher) and report median + p95, not a single lucky run.
- Always test multiple input shapes (e.g., `random`, `nearly_sorted`, `reversed`, `skewed`), not just uniform random data.
- Clone mutable inputs before every trial so in-place algorithms cannot hand pre-sorted data to the next contender.

## Command Quick Reference

| Command | Purpose |
| --- | --- |
| `arena list` | List built-in suites, contenders, and distributions |
| `arena demo` | Run an instant offline showcase bout (`sort`) |
| `arena init [DIR]` | Scaffold `arena_fight.py` and `arena.json` for a custom bout |
| `arena fight [SUITE\|FILE]` | Run a multi-regime fight (`--sizes`, `--distributions`, `--trials`, `--format`) |
| `arena install-host HOST --workspace DIR` | Install `/arena` into `claude`, `antigravity`, `codex`, or `cursor` |

## Bundled Resources

- **`scripts/arena.py`** — Zero-dependency Python CLI launcher.
- **`assets/suites_catalog.json`** — Machine-readable catalog of built-in suites and regimes.
- **`references/arena-methodology.md`** — Four-axis measurement methodology and disqualification rules.
- **`references/regime-analysis.md`** — How crossover detection, Pareto frontiers, and empirical Big-O work.
- **`examples/custom_fight.py`** — Worked custom fight file including an intentionally buggy contender to demonstrate `DQ`.
- **`examples/worked-session.md`** — Complete sample session and output interpretation.
