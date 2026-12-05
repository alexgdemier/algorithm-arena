"""Worked custom fight example: Two-Sum variants (including one buggy contender)."""

import random

SUITE_NAME = "two_sum"
SUITE_DESCRIPTION = "Find pair indices summing to target (demonstrates DQ on buggy contender)"
DEFAULT_SIZES = [50, 250, 1000]
DISTRIBUTIONS = ["random", "no_solution"]


def generate_input(size: int, dist: str, seed: int) -> tuple[list[int], int]:
    rng = random.Random(seed)
    nums = [rng.randint(1, size * 10) for _ in range(size)]
    if dist == "no_solution" or size < 2:
        return nums, -999
    i, j = rng.sample(range(size), 2)
    return nums, nums[i] + nums[j]


def oracle(payload: tuple[list[int], int]) -> bool:
    nums, target = payload
    seen: set[int] = set()
    for x in nums:
        if (target - x) in seen:
            return True
        seen.add(x)
    return False


def algo_hash_set(payload: tuple[list[int], int]) -> bool:
    return oracle(payload)


def algo_sort_two_pointers(payload: tuple[list[int], int]) -> bool:
    nums, target = payload
    arr = sorted(nums)
    lo, hi = 0, len(arr) - 1
    while lo < hi:
        s = arr[lo] + arr[hi]
        if s == target:
            return True
        if s < target:
            lo += 1
        else:
            hi -= 1
    return False


def algo_brute_force(payload: tuple[list[int], int]) -> bool:
    nums, target = payload
    n = len(nums)
    for i in range(n):
        for j in range(i + 1, n):
            if nums[i] + nums[j] == target:
                return True
    return False


def algo_optimistic_liar(payload: tuple[list[int], int]) -> bool:
    """Intentionally wrong contender: always claims True so the oracle disqualifies it."""
    return True
