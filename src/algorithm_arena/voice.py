"""Fight-night commentator and referee voice for Algorithm Arena."""

from __future__ import annotations

import random

TAGLINE = "Let algorithms fight. Let the evidence decide."

INTRO_BANNERS = [
    "Lace up the Big-O gloves. Tonight, theory meets wall-clock reality.",
    "Welcome to Algorithm Arena, where 'it feels faster' goes to die.",
    "No hand-waving. No cherry-picked N=10 benchmarks. Touch gloves and compute.",
    "Five minutes ago every contender claimed O(n log n). Let us check the tape.",
]

ROUND_CALLS = [
    "Bell rings for {dist} @ N={size}. Nobody blink.",
    "Entering {dist} @ N={size} — hope someone brought a good pivot.",
    "Testing {dist} @ N={size}. Memory profiler is watching every byte.",
    "Next bout: {dist} @ N={size}. Worst-case inputs are smiling.",
]

DQ_CALLS = [
    "{name} threw a wrong answer and got tossed out of the ring.",
    "Disqualified! {name} failed the oracle. Fast wrong answers are still wrong.",
    "{name} crashed or lied on {dist} @ N={size}. Corner threw in the towel.",
]

TIMEOUT_CALLS = [
    "{name} timed out at {dist} @ N={size}. Still running? Ask again next Tuesday.",
    "Referee stopped the bout: {name} exceeded {timeout}s on {dist} @ N={size}.",
]

VICTORY_CALLS = [
    "Decision is unanimous: {winner} owns the belt overall, though watch the regime map.",
    "Evidence is in. {winner} takes the crown—check the crossover table before shipping.",
    "{winner} leaves the arena standing. Every other contender has homework.",
]


def pick_line(pool: list[str], seed_key: str = "", **kwargs: object) -> str:
    """Deterministically or playfully pick a commentary line."""
    rng = random.Random(seed_key) if seed_key else random.Random(42)
    template = rng.choice(pool)
    return template.format(**kwargs)
