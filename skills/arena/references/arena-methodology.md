# Algorithm Arena Methodology

Algorithm Arena evaluates every contender on four independent axes per `(size, distribution)` cell:

1. **Accuracy & Oracle Gate**:
   - Every contender runs on a cloned input before timing begins.
   - Output is checked against the suite's reference oracle (exact match, float tolerance `rtol`/`atol`, or custom scorer).
   - Any contender that raises an exception, exceeds `--timeout`, exceeds `--memory-limit`, or fails the oracle is marked **DQ (Disqualified)** and excluded from winning that regime.

2. **Speed (Wall-Clock & Tail Latency)**:
   - Runs `--warmup` unmeasured iterations to prime caches and bytecode paths.
   - Runs `--trials` measured iterations using `time.perf_counter_ns()`.
   - Reports **median**, **p95**, **min**, **max**, **IQR**, and **throughput (items/sec)**.

3. **Memory (Peak Allocation)**:
   - Runs an isolated `tracemalloc` pass on a fresh cloned input.
   - Records peak traced allocation in KB (`peak_memory_kb`).

4. **Computational Cost**:
   - Records process CPU time (`time.process_time_ns()`).
   - Counts total function calls via `cProfile` (`function_calls`), or explicit `ops` if a contender returns `{"__arena_result__": value, "ops": count}`.
