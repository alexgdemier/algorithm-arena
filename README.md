<p align="center"><img src="assets/logo.png" width="220" alt="Algorithm Arena logo"></p>

<h1 align="center">Algorithm Arena</h1>

<p align="center"><i>Let algorithms fight. Let the evidence decide.</i></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT License"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/version-1.0.0-orange" alt="Version 1.0.0"></a>
  <a href="#install"><img src="https://img.shields.io/badge/platforms-Claude%20%7C%20Antigravity%20%7C%20ChatGPT%20%2F%20Codex-0ea5a4" alt="Supported Platforms"></a>
  <a href="https://github.com/himanshu5trpth/algorithm-arena/actions/workflows/ci.yml"><img src="https://github.com/himanshu5trpth/algorithm-arena/actions/workflows/ci.yml/badge.svg" alt="CI Status"></a>
</p>

Algorithm Arena (`/arena`) implements or loads competing algorithms for the same problem, verifies every contender against a correctness oracle, measures **accuracy**, **speed**, **peak memory**, and **computational cost** across input sizes and data distributions, and reports **where each algorithm performs best**.

## Why it matters and who benefits

Single-size microbenchmarks lie. An `O(n^2)` insertion sort often beats `O(n log n)` merge sort when `N = 20` or the input is nearly sorted, while a hash index wins queries at the cost of `O(n)` extra memory. Picking an algorithm from Big-O folklore or one lucky `timeit` run ships slow or memory-heavy code.

- **Developers** test real candidate implementations on realistic input shapes (`random`, `nearly_sorted`, `reversed`, `skewed`, `sparse_graph`, `dense_graph`) and get concrete hybrid dispatch thresholds.
- **Researchers and engineers** measure empirical scaling exponents, Pareto frontiers (speed vs. memory vs. call cost), and tail latency (`p95`, `IQR`) without external dependencies.
- **Students** see classic algorithms (`quicksort`, `mergesort`, `kmp`, `boyer_moore_horspool`, `dijkstra`, `bellman_ford`) compete head-to-head with automatic disqualification when a buggy implementation fails the oracle.

## How it works

![Algorithm Arena quick overview](assets/overview.png)

## See it run

![Algorithm Arena terminal walkthrough](assets/demo.gif)

[Read the full recorded command transcript](assets/demo-transcript.txt)

## Quick start

Run the zero-install checkout launcher against the built-in suites or the worked custom fight example:

```sh
python arena.py demo
python arena.py list
python arena.py fight sort --sizes 20,100,500 --format html --output arena-report.html
python arena.py fight skills/arena/examples/custom_fight.py --format markdown
python arena.py init my_bout --dry-run
python arena.py fight knapsack
python arena.py fight rle-compress
```

## Install

Requires Python 3.11 or newer. Runs on the Python standard library alone with zero external packages.

### Terminal CLI

```sh
git clone https://github.com/himanshu5trpth/algorithm-arena.git
cd algorithm-arena
python -m pip install .
arena --help
```

### Claude

Install as a Claude Code plugin from GitHub:

```text
/plugin marketplace add himanshu5trpth/algorithm-arena
/plugin install algorithm-arena@algorithm-arena-marketplace
/algorithm-arena:arena
```

Or copy the portable skill into a local workspace (uses `/arena`):

```sh
python arena.py install-host claude --workspace /path/to/your/project
```

### Antigravity

Install the portable skill into your Antigravity workspace (uses `/arena`):

```sh
git clone https://github.com/himanshu5trpth/algorithm-arena.git
cd algorithm-arena
python arena.py install-host antigravity --workspace /path/to/your/project
```

This repository also ships `.agents/plugins/marketplace.json` and root `plugin.json` for native Antigravity plugin discovery.

### ChatGPT / Codex

Install the portable skill into a Codex workspace (uses `$arena`):

```sh
git clone https://github.com/himanshu5trpth/algorithm-arena.git
cd algorithm-arena
python arena.py install-host codex --workspace /path/to/your/project
```

For ChatGPT environments that load local plugins, point directly to the repository root (`plugin.json`).

### Direct ZIP download

[Download the source ZIP](https://github.com/himanshu5trpth/algorithm-arena/archive/refs/heads/main.zip), extract it, and run `python arena.py --help` directly or install with `python -m pip install .`.

## Detailed workflow

![Algorithm Arena full component architecture](assets/architecture.png)

1. **Load Contenders & Regimes (`arena list` / `arena init`)**: Resolves one of seven built-in suites (`sort`, `search`, `string-match`, `shortest-path`, `dedup`, `knapsack`, `rle-compress`) or loads a custom Python fight file (`ARENA_SPEC` or `algo_*` functions + `generate_input` + `oracle`) and optional JSON `--config`.
2. **Oracle & Timeout Gate**: Clones every input before execution so in-place algorithms cannot corrupt later contenders. Any contender that raises an exception, exceeds `--timeout`, exceeds `--memory-limit`, or mismatches the oracle is disqualified (`DQ`) immediately.
3. **Four-Axis Profiler**: Runs `--warmup` iterations, then `--trials` timed runs via `time.perf_counter_ns()` (median, p95, min, max, IQR, throughput), an isolated `tracemalloc` pass for peak KB, and `time.process_time_ns()` + `cProfile` call counts for computational cost.
4. **Regime & Crossover Analyzer**: Ranks winners per `(N, distribution)` cell, detects input-size crossover points where one algorithm overtakes another, fits empirical scaling exponents (`~O(n)`, `~O(n log n)`, `~O(n^2)`), computes the Pareto frontier, and generates hybrid dispatch rules.
5. **Report (`--format text|json|markdown|html`)**: Prints a terminal Tale of the Tape, exports machine-readable JSON or GitHub Markdown, or writes a self-contained offline HTML dashboard with inline SVG scaling curves.

## Command Options

| Option | Purpose |
| --- | --- |
| `arena fight [SUITE\|FILE]` | Run a multi-regime bout on a built-in suite or `.py` file |
| `--sizes 20,100,500` | Override input sizes to sweep |
| `--distributions d1,d2` | Override input distributions |
| `--trials N` / `--warmup N` | Set measured trials (default 5) and warmup runs (default 1) |
| `--timeout SEC` / `--memory-limit KB` | Disqualify contenders exceeding time or memory caps |
| `--format text\|json\|markdown\|html` | Choose output format |
| `--output PATH` | Write report to a file |
| `--config PATH` | Load fight parameters from JSON |
| `--verbose` | Print per-round progress and raw cell telemetry |
| `--dry-run` | Validate the fight card without running benchmarks |
| `--version` / `--help` | Print version or CLI help |
