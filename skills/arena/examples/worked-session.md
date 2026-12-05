# Worked Session — Algorithm Arena (`/arena`)

## 1. Run a built-in showcase fight

```sh
python arena.py demo
```

## 2. Run a custom fight with a buggy contender

```sh
python arena.py fight skills/arena/examples/custom_fight.py --format markdown
```

### What happens

1. `algo_optimistic_liar` passes `random` (when a pair exists) and immediately gets **DQ (Disqualified)** on `no_solution` when it lies and returns `True` instead of `False`.
2. `algo_brute_force` wins or stays competitive at `N=50` with near-zero auxiliary memory (`tracemalloc` shows minimal overhead).
3. `algo_hash_set` dominates `N=250` and `N=1000` in speed (`~O(n)`), while `algo_sort_two_pointers` sits on the **Pareto Frontier** when memory or sorting is prioritized.
4. The **Regime Winner Matrix** and **Crossover Points** summarize exact `N` thresholds where `algo_hash_set` overtakes `algo_brute_force`.
