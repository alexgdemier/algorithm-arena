# Regime Analysis, Crossovers, and Pareto Frontiers

Single-number benchmarks hide where algorithms actually shine. Algorithm Arena analyzes the 2D matrix of `(input_size, distribution)`:

- **Regime Winner Matrix**: For each `(N, distribution)` cell, identifies the fastest passing contender, lowest-memory passing contender, and lowest-cost passing contender, plus speedup over the runner-up.
- **Crossover Detection**: Within each distribution, scans consecutive sizes `N1 < N2`. When the speed winner changes from `A` at `N1` to `B` at `N2`, it records a crossover point and emits a concrete hybrid dispatch rule (`use A for N <= N1; switch to B at N >= N2`).
- **Empirical Scaling Exponent**: Fits `log(median_ms)` against `log(N)` across passing sizes to estimate the observed growth exponent `b` (`~O(1)`, `~O(log n)`, `~O(sqrt(n))`, `~O(n)`, `~O(n log n)`, `~O(n^2)`).
- **Pareto Frontier**: Lists all fully passing contenders that are not strictly dominated across `(mean_median_ms, mean_peak_memory_kb, mean_calls)`.
