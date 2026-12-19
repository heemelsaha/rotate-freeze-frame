"""Rank plays for film review from six past samples. No future frames are read."""

import math
from collections.abc import Sequence

from rotate.screens.advantage import DEFENCE, HZ, AdvantageWindow
from rotate.screens.film import ROLES, Row

METHODS = ("margin", "gap", "pressure", "nearest", "vector")


def entry(relative: Sequence[tuple[float, float]], radius: float = 6.0) -> float:
    """Seconds to first entry under constant relative velocity, capped at two seconds."""
    if (
        len(relative) != 6
        or any(len(p) != 2 or not all(map(math.isfinite, p)) for p in relative)
        or not math.isfinite(radius)
        or radius <= 0
    ):
        raise ValueError("Need six relative positions and a positive radius")
    # Least squares slope with sample times 0..5. Sum of squared offsets is 17.5.
    x, y = relative[-1]
    vx, vy = (sum((i - 2.5) * p[j] for i, p in enumerate(relative)) * HZ / 17.5 for j in range(2))
    c = x * x + y * y - radius * radius
    if c <= 0:
        return 0.0
    a = vx * vx + vy * vy
    b = x * vx + y * vy
    disc = b * b - a * c
    if b >= 0 or disc < 0:
        return 2.0
    return min(2.0, c / (-b + math.sqrt(disc)))


def scores(history: list[Row]) -> dict[str, dict[str, float]]:
    if len(history) != 6 or any(
        set(f) != set(ROLES)
        or any(len(p) != 2 or not all(math.isfinite(x) for x in p) for p in f.values())
        for f in history
    ):
        raise ValueError("Need six complete finite ten-player samples")
    model = AdvantageWindow()
    out = {}
    for k in "ABC":
        e = model.estimate(history, k)
        if not e["open"]:
            continue
        paths = {d: [(f[d][0] - f[k][0], f[d][1] - f[k][1]) for f in history] for d in DEFENCE}
        path = min(paths.values(), key=lambda p: math.hypot(*p[-1]))
        gap = math.hypot(*path[-1])
        approach = (math.hypot(*path[0]) - gap) * HZ / 5
        nearest = min(2.0, (gap - model.radius) / approach) if approach > 0 else 2.0
        out[k] = dict(
            margin=e["margin"],
            gap=e["gap"],
            pressure=e["pressure"],
            nearest=nearest - e["need"],
            vector=min(entry(p) for p in paths.values()) - e["need"],
        )
    return out


def rank(
    plays: Sequence[dict[str, dict[str, float]]], method: str = "margin"
) -> list[tuple[int, str]]:
    """Return (input index, receiver) for each play with an open option, most fragile first."""
    if method not in METHODS:
        raise ValueError("Unknown strategy")
    order = []
    for i, options in enumerate(plays):
        if options:
            player = min(options, key=lambda k: (options[k][method], k))
            order.append((i, player))
    return sorted(order, key=lambda pair: plays[pair[0]][pair[1]][method])


def shortlist(rows: list[Row], budget: int, method: str = "margin") -> list[Row]:
    """One game of prequalified clips. Return only identifiers and decision-time scores."""
    from rotate.screens.film import Screen

    if budget < 1 or not rows:
        raise ValueError("Supply clips and a positive budget")
    ids: list[str] = []
    features = []
    for raw in rows:
        play = Screen.model_validate(raw)
        if play.id in ids or len(play.frames) < 26 or any(t <= 25 for t in play.pass_frames or []):
            raise ValueError("Require unique IDs, 26 frames and original handler control")
        ids.append(play.id)
        features.append(scores(play.frames[20:26]))
    return [
        dict(id=ids[i], receiver=k, method=method, score=features[i][k][method])
        for i, k in rank(features, method)[:budget]
    ]


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clips", type=Path)
    parser.add_argument("--budget", type=int, default=10)
    parser.add_argument("--method", choices=METHODS, default="margin")
    args = parser.parse_args()
    print(
        json.dumps(
            shortlist(json.loads(args.clips.read_text()), args.budget, args.method),
            indent=2,
            allow_nan=False,
        )
    )
