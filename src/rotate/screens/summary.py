"""Game-clustered summaries for the screen study. Frames and picks are not independent games."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Collection
from typing import Any

import numpy as np

Rows = list[dict[str, Any]]
Statistic = Callable[[Rows], float]


def mean_difference(rows: Rows, key: str, field: str, a: str, b: str) -> float:
    """Mean of ``key`` where ``field == a`` minus the mean where ``field == b``."""
    first = [r[key] for r in rows if r[field] == a]
    second = [r[key] for r in rows if r[field] == b]
    if not first or not second:
        raise ValueError("both groups need at least one row")
    return float(np.mean(first) - np.mean(second))


def tercile_shares(rows: Rows, key: str, classes: Collection[str]) -> tuple[float, float, float]:
    """Share of rows in ``classes`` within the low, middle and high third of ``key``.

    Cut points are the order statistics at n//3 and 2n//3; boundary ties are counted in both
    adjacent groups, as in the pre-registered exploratory computation.
    """
    if len(rows) < 3:
        raise ValueError("at least three rows required")
    values = sorted(r[key] for r in rows)
    low_cut, high_cut = values[len(values) // 3], values[2 * len(values) // 3]

    def share(lo: float, hi: float) -> float:
        group = [r["next_class"] in classes for r in rows if lo <= r[key] <= hi]
        return float(np.mean(group))

    return (
        share(float("-inf"), low_cut),
        share(low_cut, high_cut),
        share(high_cut, float("inf")),
    )


def tercile_contrast(rows: Rows, key: str, classes: Collection[str]) -> float:
    low, _, high = tercile_shares(rows, key, classes)
    return high - low


def by_game(rows: Rows) -> dict[str, Rows]:
    grouped: dict[str, Rows] = defaultdict(list)
    for row in rows:
        grouped[row["game"]].append(row)
    return dict(sorted(grouped.items()))


def game_bootstrap(
    statistic: Statistic, rows: Rows, replicates: int, seed: int
) -> tuple[float, float] | None:
    """95% percentile interval resampling whole games with replacement."""
    grouped = by_game(rows)
    games = list(grouped)
    rng = np.random.default_rng(seed)
    values = []
    for _ in range(replicates):
        sample: Rows = []
        for index in rng.integers(0, len(games), len(games)):
            sample.extend(grouped[games[index]])
        try:
            values.append(statistic(sample))
        except ValueError:
            continue
    if len(values) < 0.9 * replicates:
        return None
    return float(np.percentile(values, 2.5)), float(np.percentile(values, 97.5))


def same_sign_games(statistic: Statistic, rows: Rows, estimate: float) -> tuple[int, int]:
    """Games whose own estimate has the sign of the pooled estimate, and games evaluable."""
    agree = evaluable = 0
    for game_rows in by_game(rows).values():
        try:
            value = statistic(game_rows)
        except ValueError:
            continue
        evaluable += 1
        agree += (value > 0) == (estimate > 0)
    return agree, evaluable


def report(statistic: Statistic, rows: Rows, replicates: int, seed: int) -> dict[str, Any]:
    try:
        estimate = statistic(rows)
    except ValueError as error:
        return {"estimate": None, "reason": str(error), "n": len(rows)}
    agree, evaluable = same_sign_games(statistic, rows, estimate)
    return {
        "estimate": estimate,
        "ci95_game_bootstrap": game_bootstrap(statistic, rows, replicates, seed),
        "same_sign_games": agree,
        "evaluable_games": evaluable,
        "n": len(rows),
    }
