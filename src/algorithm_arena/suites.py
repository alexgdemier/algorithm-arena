"""Built-in Algorithm Arena problem suites, contenders, and regime generators."""

from __future__ import annotations

import bisect
import heapq
import math
import random
from collections import deque
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from itertools import groupby
from typing import Any, Callable


@dataclass
class ArenaSuite:
    """Definition of a benchmarkable algorithm problem suite."""

    name: str
    description: str
    default_sizes: list[int]
    distributions: list[str]
    contenders: dict[str, Callable[..., Any]]
    generator: Callable[[int, str, int], Any]
    oracle: Callable[[Any], Any]
    metadata: dict[str, dict[str, str]]


# ---------------------------------------------------------------------------
# 1. SORT SUITE
# ---------------------------------------------------------------------------

def _sort_timsort(arr: list[int]) -> list[int]:
    return sorted(arr)


def _sort_insertion(arr: list[int]) -> list[int]:
    a = arr.copy()
    for i in range(1, len(a)):
        key = a[i]
        j = i - 1
        while j >= 0 and a[j] > key:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = key
    return a


def _sort_merge(arr: list[int]) -> list[int]:
    if len(arr) <= 1:
        return arr.copy()
    mid = len(arr) // 2
    left = _sort_merge(arr[:mid])
    right = _sort_merge(arr[mid:])
    merged: list[int] = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


def _sort_quick_3way(arr: list[int]) -> list[int]:
    a = arr.copy()

    def _qs(lo: int, hi: int) -> None:
        if lo >= hi:
            return
        mid = (lo + hi) // 2
        pivot = a[mid]
        lt, i, gt = lo, lo, hi
        while i <= gt:
            if a[i] < pivot:
                a[lt], a[i] = a[i], a[lt]
                lt += 1
                i += 1
            elif a[i] > pivot:
                a[i], a[gt] = a[gt], a[i]
                gt -= 1
            else:
                i += 1
        _qs(lo, lt - 1)
        _qs(gt + 1, hi)

    _qs(0, len(a) - 1)
    return a


def _sort_heap(arr: list[int]) -> list[int]:
    h = arr.copy()
    heapq.heapify(h)
    return [heapq.heappop(h) for _ in range(len(h))]


def _gen_sort(size: int, dist: str, seed: int) -> list[int]:
    rng = random.Random(seed)
    if dist == "random":
        return [rng.randint(0, size * 4) for _ in range(size)]
    if dist == "sorted":
        return list(range(size))
    if dist == "reversed":
        return list(range(size, 0, -1))
    if dist == "nearly_sorted":
        a = list(range(size))
        swaps = max(1, size // 20)
        for _ in range(swaps):
            i, j = rng.randrange(size), rng.randrange(size)
            a[i], a[j] = a[j], a[i]
        return a
    if dist == "few_unique":
        return [rng.choice([1, 2, 3, 4, 5]) for _ in range(size)]
    raise ValueError(f"Unknown sort distribution: {dist}")


def _oracle_sort(data: list[int]) -> list[int]:
    return sorted(data)


# ---------------------------------------------------------------------------
# 2. SEARCH SUITE (sorted array + batch of queries)
# ---------------------------------------------------------------------------

def _search_linear(payload: tuple[list[int], list[int]]) -> list[int]:
    arr, queries = payload
    out: list[int] = []
    for q in queries:
        found = -1
        for idx, val in enumerate(arr):
            if val == q:
                found = idx
                break
            if val > q:
                break
        out.append(found)
    return out


def _search_binary(payload: tuple[list[int], list[int]]) -> list[int]:
    arr, queries = payload
    out: list[int] = []
    n = len(arr)
    for q in queries:
        idx = bisect.bisect_left(arr, q)
        out.append(idx if idx < n and arr[idx] == q else -1)
    return out


def _search_interpolation(payload: tuple[list[int], list[int]]) -> list[int]:
    arr, queries = payload
    n = len(arr)
    out: list[int] = []
    for q in queries:
        lo, hi = 0, n - 1
        found = -1
        while lo <= hi and arr[lo] <= q <= arr[hi]:
            if arr[lo] == arr[hi]:
                if arr[lo] == q:
                    found = lo
                break
            pos = lo + ((q - arr[lo]) * (hi - lo)) // (arr[hi] - arr[lo])
            if arr[pos] == q:
                found = pos
                break
            if arr[pos] < q:
                lo = pos + 1
            else:
                hi = pos - 1
        out.append(found)
    return out


def _search_jump(payload: tuple[list[int], list[int]]) -> list[int]:
    arr, queries = payload
    n = len(arr)
    step = max(1, int(math.isqrt(n)))
    out: list[int] = []
    for q in queries:
        prev = 0
        curr = step
        while prev < n and arr[min(curr, n) - 1] < q:
            prev = curr
            curr += step
            if prev >= n:
                break
        found = -1
        for i in range(prev, min(curr, n)):
            if arr[i] == q:
                found = i
                break
        out.append(found)
    return out


def _search_hash_index(payload: tuple[list[int], list[int]]) -> list[int]:
    arr, queries = payload
    index: dict[int, int] = {}
    for idx, val in enumerate(arr):
        if val not in index:
            index[val] = idx
    return [index.get(q, -1) for q in queries]


def _gen_search(size: int, dist: str, seed: int) -> tuple[list[int], list[int]]:
    rng = random.Random(seed)
    if dist == "uniform":
        arr = [i * 3 for i in range(size)]
        queries = [arr[rng.randrange(size)] for _ in range(min(50, max(10, size // 5)))]
        return arr, queries
    if dist == "skewed":
        arr = [int(i * i * 0.25) for i in range(size)]
        # Deduplicate strictly increasing values
        seen: set[int] = set()
        uniq: list[int] = []
        for x in arr:
            if x not in seen:
                seen.add(x)
                uniq.append(x)
        while len(uniq) < size:
            uniq.append(uniq[-1] + 1)
        queries = [uniq[rng.randrange(len(uniq))] for _ in range(min(50, max(10, size // 5)))]
        return uniq, queries
    if dist == "missing_targets":
        arr = [i * 2 for i in range(size)]
        queries = [i * 2 + 1 for i in range(min(50, max(10, size // 5)))]
        return arr, queries
    raise ValueError(f"Unknown search distribution: {dist}")


def _oracle_search(payload: tuple[list[int], list[int]]) -> list[int]:
    arr, queries = payload
    n = len(arr)
    out: list[int] = []
    for q in queries:
        idx = bisect.bisect_left(arr, q)
        out.append(idx if idx < n and arr[idx] == q else -1)
    return out


# ---------------------------------------------------------------------------
# 3. STRING MATCH SUITE
# ---------------------------------------------------------------------------

def _str_builtin(payload: tuple[str, str]) -> list[int]:
    text, pat = payload
    res: list[int] = []
    start = 0
    while True:
        idx = text.find(pat, start)
        if idx == -1:
            break
        res.append(idx)
        start = idx + 1
    return res


def _str_naive(payload: tuple[str, str]) -> list[int]:
    text, pat = payload
    n, m = len(text), len(pat)
    if m == 0:
        return list(range(n + 1))
    return [i for i in range(n - m + 1) if text[i : i + m] == pat]


def _str_kmp(payload: tuple[str, str]) -> list[int]:
    text, pat = payload
    n, m = len(text), len(pat)
    if m == 0:
        return list(range(n + 1))
    lps = [0] * m
    length = 0
    i = 1
    while i < m:
        if pat[i] == pat[length]:
            length += 1
            lps[i] = length
            i += 1
        elif length != 0:
            length = lps[length - 1]
        else:
            lps[i] = 0
            i += 1
    res: list[int] = []
    i = j = 0
    while i < n:
        if pat[j] == text[i]:
            i += 1
            j += 1
        if j == m:
            res.append(i - j)
            j = lps[j - 1]
        elif i < n and pat[j] != text[i]:
            if j != 0:
                j = lps[j - 1]
            else:
                i += 1
    return res


def _str_horspool(payload: tuple[str, str]) -> list[int]:
    text, pat = payload
    n, m = len(text), len(pat)
    if m == 0:
        return list(range(n + 1))
    if m > n:
        return []
    shift = {c: m for c in set(text)}
    for i in range(m - 1):
        shift[pat[i]] = m - 1 - i
    res: list[int] = []
    i = 0
    while i <= n - m:
        j = m - 1
        while j >= 0 and pat[j] == text[i + j]:
            j -= 1
        if j < 0:
            res.append(i)
            i += 1
        else:
            i += shift.get(text[i + m - 1], m)
    return res


def _str_rabin_karp(payload: tuple[str, str]) -> list[int]:
    text, pat = payload
    n, m = len(text), len(pat)
    if m == 0:
        return list(range(n + 1))
    if m > n:
        return []
    base, mod = 256, 1_000_000_007
    h = pow(base, m - 1, mod)
    p_hash = 0
    t_hash = 0
    for i in range(m):
        p_hash = (base * p_hash + ord(pat[i])) % mod
        t_hash = (base * t_hash + ord(text[i])) % mod
    res: list[int] = []
    for i in range(n - m + 1):
        if p_hash == t_hash and text[i : i + m] == pat:
            res.append(i)
        if i < n - m:
            t_hash = (base * (t_hash - ord(text[i]) * h) + ord(text[i + m])) % mod
    return res


def _gen_string_match(size: int, dist: str, seed: int) -> tuple[str, str]:
    rng = random.Random(seed)
    if dist == "random_dna":
        text = "".join(rng.choice("ACGT") for _ in range(size))
        pat = "".join(rng.choice("ACGT") for _ in range(min(12, max(4, size // 20))))
        return text, pat
    if dist == "repetitive_text":
        text = ("ABABAC" * ((size // 6) + 1))[:size]
        pat = "ABACABAB"
        return text, pat
    if dist == "worst_case_prefix":
        m = min(16, max(4, size // 10))
        text = "A" * max(1, size - 1) + "B"
        pat = "A" * (m - 1) + "B"
        return text, pat
    raise ValueError(f"Unknown string-match distribution: {dist}")


def _oracle_string_match(payload: tuple[str, str]) -> list[int]:
    return _str_builtin(payload)


# ---------------------------------------------------------------------------
# 4. SHORTEST PATH SUITE
# ---------------------------------------------------------------------------

def _sp_dijkstra(payload: tuple[int, list[list[tuple[int, int]]], int]) -> list[int]:
    n, adj, src = payload
    inf = 10**15
    dist = [inf] * n
    dist[src] = 0
    pq: list[tuple[int, int]] = [(0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                heapq.heappush(pq, (nd, v))
    return [d if d < inf else -1 for d in dist]


def _sp_bellman_ford(payload: tuple[int, list[list[tuple[int, int]]], int]) -> list[int]:
    n, adj, src = payload
    inf = 10**15
    dist = [inf] * n
    dist[src] = 0
    edges = [(u, v, w) for u in range(n) for v, w in adj[u]]
    for _ in range(n - 1):
        changed = False
        for u, v, w in edges:
            if dist[u] < inf and dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                changed = True
        if not changed:
            break
    return [d if d < inf else -1 for d in dist]


def _sp_spfa(payload: tuple[int, list[list[tuple[int, int]]], int]) -> list[int]:
    n, adj, src = payload
    inf = 10**15
    dist = [inf] * n
    in_q = [False] * n
    dist[src] = 0
    q: deque[int] = deque([src])
    in_q[src] = True
    while q:
        u = q.popleft()
        in_q[u] = False
        for v, w in adj[u]:
            if dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                if not in_q[v]:
                    q.append(v)
                    in_q[v] = True
    return [d if d < inf else -1 for d in dist]


def _gen_shortest_path(size: int, dist: str, seed: int) -> tuple[int, list[list[tuple[int, int]]], int]:
    rng = random.Random(seed)
    n = max(4, size)
    adj: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    if dist == "sparse_graph":
        for u in range(n - 1):
            adj[u].append((u + 1, rng.randint(1, 20)))
        for _ in range(n * 2):
            u, v = rng.randrange(n), rng.randrange(n)
            if u != v:
                adj[u].append((v, rng.randint(1, 50)))
    elif dist == "dense_graph":
        for u in range(n):
            for v in range(n):
                if u != v and rng.random() < 0.45:
                    adj[u].append((v, rng.randint(1, 30)))
    elif dist == "unit_weight":
        for u in range(n - 1):
            adj[u].append((u + 1, 1))
        for _ in range(n * 2):
            u, v = rng.randrange(n), rng.randrange(n)
            if u != v:
                adj[u].append((v, 1))
    else:
        raise ValueError(f"Unknown shortest-path distribution: {dist}")
    return n, adj, 0


def _oracle_shortest_path(payload: tuple[int, list[list[tuple[int, int]]], int]) -> list[int]:
    return _sp_dijkstra(payload)


# ---------------------------------------------------------------------------
# 5. DEDUP SUITE (order-preserving deduplication)
# ---------------------------------------------------------------------------

def _dedup_dict_fromkeys(arr: list[int]) -> list[int]:
    return list(dict.fromkeys(arr))


def _dedup_hash_set(arr: list[int]) -> list[int]:
    seen: set[int] = set()
    out: list[int] = []
    for x in arr:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


def _dedup_sort_scan(arr: list[int]) -> list[int]:
    if not arr:
        return []
    indexed = sorted((val, idx) for idx, val in enumerate(arr))
    first_pos: list[tuple[int, int]] = []
    prev = object()
    for val, idx in indexed:
        if val != prev:
            first_pos.append((idx, val))
            prev = val
    first_pos.sort()
    return [val for _, val in first_pos]


def _dedup_nested_loop(arr: list[int]) -> list[int]:
    out: list[int] = []
    for x in arr:
        if x not in out:
            out.append(x)
    return out


def _gen_dedup(size: int, dist: str, seed: int) -> list[int]:
    rng = random.Random(seed)
    if dist == "low_duplicates":
        return [rng.randint(0, max(1, size * 2)) for _ in range(size)]
    if dist == "high_duplicates":
        return [rng.randint(0, max(1, min(10, size // 5))) for _ in range(size)]
    if dist == "all_unique":
        vals = list(range(size))
        rng.shuffle(vals)
        return vals
    raise ValueError(f"Unknown dedup distribution: {dist}")


def _oracle_dedup(arr: list[int]) -> list[int]:
    return list(dict.fromkeys(arr))


# ---------------------------------------------------------------------------
# 6. KNAPSACK SUITE (0/1 knapsack)
# ---------------------------------------------------------------------------

KnapsackInput = tuple[list[tuple[int, int]], int]


def _knapsack_dp(payload: KnapsackInput) -> int:
    items, capacity = payload
    dp = [0] * (capacity + 1)

    for weight, value in items:
        for remaining in range(capacity, weight - 1, -1):
            dp[remaining] = max(
                dp[remaining],
                dp[remaining - weight] + value,
            )

    return dp[capacity]


def _knapsack_memoized(payload: KnapsackInput) -> int:
    items, capacity = payload

    @lru_cache(maxsize=None)
    def solve(index: int, remaining: int) -> int:
        if index == len(items) or remaining == 0:
            return 0

        weight, value = items[index]
        best = solve(index + 1, remaining)

        if weight <= remaining:
            best = max(
                best,
                value + solve(index + 1, remaining - weight),
            )

        return best

    return solve(0, capacity)


def _knapsack_greedy_ratio(payload: KnapsackInput) -> int:
    items, capacity = payload
    ordered = sorted(
        items,
        key=lambda item: Fraction(item[1], item[0]),
        reverse=True,
    )

    total = 0

    for weight, value in ordered:
        if weight <= capacity:
            capacity -= weight
            total += value

    return total


def _knapsack_branch_and_bound(payload: KnapsackInput) -> int:
    items, capacity = payload
    ordered = sorted(
        items,
        key=lambda item: Fraction(item[1], item[0]),
        reverse=True,
    )

    n = len(ordered)
    best = _knapsack_greedy_ratio(payload)

    def upper_bound(
        index: int,
        remaining: int,
        value: int,
    ) -> int:
        bound = value

        for i in range(index, n):
            weight, profit = ordered[i]

            if weight <= remaining:
                remaining -= weight
                bound += profit
            else:
                bound += (profit * remaining) // weight
                break

        return bound

    stack = [(0, capacity, 0)]

    while stack:
        index, remaining, value = stack.pop()

        best = max(best, value)

        if index == n or remaining == 0:
            continue

        if upper_bound(index, remaining, value) <= best:
            continue

        weight, profit = ordered[index]

        stack.append((index + 1, remaining, value))

        if weight <= remaining:
            stack.append(
                (
                    index + 1,
                    remaining - weight,
                    value + profit,
                )
            )

    return best


def _gen_knapsack(
    size: int,
    dist: str,
    seed: int,
) -> KnapsackInput:
    rng = random.Random(seed)

    if dist == "uniform":
        items = [
            (rng.randint(1, 30), rng.randint(1, 100))
            for _ in range(size)
        ]
        capacity = sum(weight for weight, _ in items) // 2

    elif dist == "tight_capacity":
        items = [
            (rng.randint(5, 50), rng.randint(1, 100))
            for _ in range(size)
        ]
        capacity = sum(weight for weight, _ in items) // 5

    elif dist == "value_skewed":
        items = [
            (
                rng.randint(1, 30),
                rng.randint(100, 500)
                if rng.random() < 0.15
                else rng.randint(1, 30),
            )
            for _ in range(size)
        ]
        capacity = sum(weight for weight, _ in items) // 3

    else:
        raise ValueError(f"Unknown knapsack distribution: {dist}")

    return items, capacity


def _oracle_knapsack(payload: KnapsackInput) -> int:
    items, capacity = payload
    previous = [0] * (capacity + 1)

    for weight, value in items:
        current = previous.copy()

        for remaining in range(weight, capacity + 1):
            current[remaining] = max(
                previous[remaining],
                previous[remaining - weight] + value,
            )

        previous = current

    return previous[capacity]


# ---------------------------------------------------------------------------
# 7. RLE COMPRESSION SUITE
# ---------------------------------------------------------------------------

def _rle_loop(data: bytes) -> bytes:
    if not data:
        return b""

    output = bytearray()
    current = data[0]
    count = 0

    for value in data:
        if value == current and count < 255:
            count += 1
        else:
            output.extend((count, current))
            current = value
            count = 1

    output.extend((count, current))
    return bytes(output)


def _rle_groupby(data: bytes) -> bytes:
    output = bytearray()

    for value, group in groupby(data):
        count = sum(1 for _ in group)

        while count > 255:
            output.extend((255, value))
            count -= 255

        if count:
            output.extend((count, value))

    return bytes(output)


def _rle_chunked(data: bytes) -> bytes:
    output = bytearray()
    chunk_size = 256
    current = None
    count = 0

    for start in range(0, len(data), chunk_size):
        chunk = data[start : start + chunk_size]

        for value, group in groupby(chunk):
            run_length = sum(1 for _ in group)

            if value != current:
                if count:
                    output.extend((count, current))

                current = value
                count = 0

            count += run_length

            while count >= 255:
                output.extend((255, value))
                count -= 255

    if count:
        output.extend((count, current))

    return bytes(output)


def _gen_rle(size: int, dist: str, seed: int) -> bytes:
    rng = random.Random(seed)

    if dist == "sparse":
        return bytes(
            rng.randint(1, 255)
            if rng.random() < 0.02
            else 0
            for _ in range(size)
        )

    if dist == "long_runs":
        output = bytearray()

        while len(output) < size:
            value = rng.randrange(256)
            length = min(
                rng.randint(16, 512),
                size - len(output),
            )
            output.extend(bytes([value]) * length)

        return bytes(output)

    if dist == "noisy":
        return bytes(
            rng.randrange(256)
            for _ in range(size)
        )

    raise ValueError(f"Unknown RLE distribution: {dist}")


def _oracle_rle(data: bytes) -> bytes:
    output = bytearray()
    index = 0

    while index < len(data):
        value = data[index]
        end = index + 1

        while (
            end < len(data)
            and data[end] == value
            and end - index < 255
        ):
            end += 1

        output.extend((end - index, value))
        index = end

    return bytes(output)


SUITES: dict[str, ArenaSuite] = {
    "sort": ArenaSuite(
        name="sort",
        description="Comparison & hybrid sorting algorithms across input shapes",
        default_sizes=[20, 100, 500, 1500],
        distributions=["random", "nearly_sorted", "reversed", "few_unique"],
        contenders={
            "timsort_builtin": _sort_timsort,
            "insertionsort": _sort_insertion,
            "mergesort": _sort_merge,
            "quicksort_3way": _sort_quick_3way,
            "heapsort": _sort_heap,
        },
        generator=_gen_sort,
        oracle=_oracle_sort,
        metadata={
            "timsort_builtin": {"complexity": "O(n log n) / O(n) best", "notes": "Python C Timsort"},
            "insertionsort": {"complexity": "O(n^2) / O(n) nearly-sorted", "notes": "Low overhead for tiny N"},
            "mergesort": {"complexity": "O(n log n)", "notes": "Stable, extra O(n) list slices"},
            "quicksort_3way": {"complexity": "O(n log n) avg", "notes": "3-way partition handles duplicates"},
            "heapsort": {"complexity": "O(n log n)", "notes": "Heapify + pop"},
        },
    ),
    "search": ArenaSuite(
        name="search",
        description="Sorted-array & indexed search strategies across query workloads",
        default_sizes=[100, 1000, 5000],
        distributions=["uniform", "skewed", "missing_targets"],
        contenders={
            "binary_search": _search_binary,
            "interpolation_search": _search_interpolation,
            "jump_search": _search_jump,
            "linear_search": _search_linear,
            "hash_index": _search_hash_index,
        },
        generator=_gen_search,
        oracle=_oracle_search,
        metadata={
            "binary_search": {"complexity": "O(k log n)", "notes": "bisect_left, zero extra index"},
            "interpolation_search": {"complexity": "O(k log log n) uniform", "notes": "Degrades on skewed data"},
            "jump_search": {"complexity": "O(k sqrt(n))", "notes": "Block jumps"},
            "linear_search": {"complexity": "O(k * n)", "notes": "Baseline scan"},
            "hash_index": {"complexity": "O(n + k)", "notes": "High memory build, O(1) queries"},
        },
    ),
    "string-match": ArenaSuite(
        name="string-match",
        description="Substring pattern matching algorithms across text regimes",
        default_sizes=[200, 1000, 4000],
        distributions=["random_dna", "repetitive_text", "worst_case_prefix"],
        contenders={
            "builtin_find": _str_builtin,
            "boyer_moore_horspool": _str_horspool,
            "kmp": _str_kmp,
            "rabin_karp": _str_rabin_karp,
            "naive_scan": _str_naive,
        },
        generator=_gen_string_match,
        oracle=_oracle_string_match,
        metadata={
            "builtin_find": {"complexity": "O(n + m)", "notes": "CPython C fast-search"},
            "boyer_moore_horspool": {"complexity": "O(n/m) avg", "notes": "Bad-character skips"},
            "kmp": {"complexity": "O(n + m) worst", "notes": "Prefix-table guaranteed linear"},
            "rabin_karp": {"complexity": "O(n + m) avg", "notes": "Rolling hash"},
            "naive_scan": {"complexity": "O(n * m)", "notes": "Simple slicing"},
        },
    ),
    "shortest-path": ArenaSuite(
        name="shortest-path",
        description="Single-source shortest-path algorithms across graph densities",
        default_sizes=[20, 60, 120],
        distributions=["sparse_graph", "dense_graph", "unit_weight"],
        contenders={
            "dijkstra_heap": _sp_dijkstra,
            "spfa_queue": _sp_spfa,
            "bellman_ford": _sp_bellman_ford,
        },
        generator=_gen_shortest_path,
        oracle=_oracle_shortest_path,
        metadata={
            "dijkstra_heap": {"complexity": "O((V + E) log V)", "notes": "Non-negative weights"},
            "spfa_queue": {"complexity": "O(E) avg / O(VE) worst", "notes": "Queue-based relaxation"},
            "bellman_ford": {"complexity": "O(V * E)", "notes": "Handles negative edges"},
        },
    ),
    "dedup": ArenaSuite(
        name="dedup",
        description="Order-preserving deduplication algorithms across duplicate ratios",
        default_sizes=[50, 300, 1200],
        distributions=["low_duplicates", "high_duplicates", "all_unique"],
        contenders={
            "dict_fromkeys": _dedup_dict_fromkeys,
            "hash_set": _dedup_hash_set,
            "sort_and_scan": _dedup_sort_scan,
            "nested_loop": _dedup_nested_loop,
        },
        generator=_gen_dedup,
        oracle=_oracle_dedup,
        metadata={
            "dict_fromkeys": {"complexity": "O(n)", "notes": "CPython C dict insertion order"},
            "hash_set": {"complexity": "O(n)", "notes": "Pure Python set + list"},
            "sort_and_scan": {"complexity": "O(n log n)", "notes": "Sort-based dedup"},
            "nested_loop": {"complexity": "O(n^2)", "notes": "Minimal memory for tiny N"},
        },
    ),

    "knapsack": ArenaSuite(
        name="knapsack",
        description="0/1 knapsack algorithms across item and capacity regimes",
        default_sizes=[10, 25, 50],
        distributions=[
            "uniform",
            "tight_capacity",
            "value_skewed",
        ],
        contenders={
            "dp_01": _knapsack_dp,
            "memoized": _knapsack_memoized,
            "branch_and_bound": _knapsack_branch_and_bound,
            "greedy_ratio": _knapsack_greedy_ratio,
        },
        generator=_gen_knapsack,
        oracle=_oracle_knapsack,
        metadata={
            "dp_01": {
                "complexity": "O(n * W)",
                "notes": "Bottom-up DP with O(W) memory",
            },
            "memoized": {
                "complexity": "O(n * W)",
                "notes": "Top-down DP with cached subproblems",
            },
            "branch_and_bound": {
                "complexity": "O(n * 2^n) worst",
                "notes": "Fractional upper bound for pruning",
            },
            "greedy_ratio": {
                "complexity": "O(n log n)",
                "notes": "Heuristic; not guaranteed optimal for 0/1 knapsack",
            },
        },
    ),
    "rle-compress": ArenaSuite(
        name="rle-compress",
        description="Run-length encoding across sparse and noisy byte streams",
        default_sizes=[100, 1000, 10000],
        distributions=[
            "sparse",
            "long_runs",
            "noisy",
        ],
        contenders={
            "loop": _rle_loop,
            "groupby": _rle_groupby,
            "chunked": _rle_chunked,
        },
        generator=_gen_rle,
        oracle=_oracle_rle,
        metadata={
            "loop": {
                "complexity": "O(n)",
                "notes": "Single-pass byte counter",
            },
            "groupby": {
                "complexity": "O(n)",
                "notes": "Consecutive grouping with itertools.groupby",
            },
            "chunked": {
                "complexity": "O(n)",
                "notes": "Block processing with cross-block run preservation",
            },
        },
    ),

}
