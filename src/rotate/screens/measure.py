"""Off-ball help geometry behind a ball screen. Pure functions on positions in feet."""

from __future__ import annotations

import hashlib
import itertools
import json
import math
from importlib.resources import files
from typing import Any

PARAMS_SHA256 = "b0bc2a6492d588ad34f57f406e5bcc6918308e3d5550cb2ebc8ef758262d9db7"
Point = tuple[float, float]


def load_params() -> dict[str, Any]:
    raw = files("rotate.screens").joinpath("measure_v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PARAMS_SHA256:
        raise ValueError("Screen-measure parameters differ from the frozen v1 digest")
    params: dict[str, Any] = json.loads(raw)
    return params


def distance(a: Point, b: Point) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def assign_matchups(
    defenders: list[str],
    attackers: list[str],
    positions: dict[str, Point],
    provider: dict[str, str],
) -> tuple[dict[str, str], bool]:
    """Map each off-ball defender to an off-ball attacker.

    The provider matchup is used when it covers all three defenders one-to-one; otherwise the
    assignment minimising total defender-attacker distance is used. Returns (mapping, provider?).
    """
    if len(defenders) != 3 or len(attackers) != 3:
        raise ValueError("exactly three off-ball defenders and attackers required")
    kept = {d: o for d, o in provider.items() if d in defenders and o in attackers}
    if len(kept) == 3 and len(set(kept.values())) == 3:
        return {d: kept[d] for d in defenders}, True
    best = min(
        itertools.permutations(attackers),
        key=lambda order: sum(
            distance(positions[d], positions[o]) for d, o in zip(defenders, order, strict=True)
        ),
    )
    return dict(zip(defenders, best, strict=True)), False


def help_state(
    positions: dict[str, Point],
    matchups: dict[str, str],
    screener: str,
    hoop: Point,
    paint_radius_ft: float,
) -> dict[str, Any]:
    """Off-ball defender state at one frame (feet).

    sag: mean defender-to-own-man distance; maxsag: its maximum; tag: nearest off-ball
    defender to the screener; paint: off-ball defenders within the paint radius of the hoop;
    low: nearest off-ball defender to the hoop.
    """
    sag = {d: distance(positions[d], positions[o]) for d, o in matchups.items()}
    return {
        "sag": sum(sag.values()) / len(sag),
        "maxsag": max(sag.values()),
        "tag": min(distance(positions[d], positions[screener]) for d in matchups),
        "paint": sum(distance(positions[d], hoop) < paint_radius_ft for d in matchups),
        "low": min(distance(positions[d], hoop) for d in matchups),
        "sag_by_attacker": {o: sag[d] for d, o in matchups.items()},
    }


def derived(start: dict[str, Any], at: dict[str, Any]) -> dict[str, float]:
    """Pre-registered pick-level measures: DSAG is the change in sag from the pick frame."""
    return {
        "DSAG": at["sag"] - start["sag"],
        "TAG": at["tag"],
        "SAG": at["sag"],
        "MAXSAG": at["maxsag"],
        "PAINT": float(at["paint"]),
        "LOW": at["low"],
    }
