"""Compare two pauses on one screen. All coordinates and margins are in feet."""

import math
from collections.abc import Mapping
from dataclasses import dataclass

from rotate.screens.measure import Point
from rotate.screens.models import help_measures


@dataclass(frozen=True)
class Snapshot:
    help_ft: float
    relocation_ft: float
    leader: str


@dataclass(frozen=True)
class Comparison:
    first: Snapshot
    last: Snapshot
    switched: bool | None


def lead(help_ft: float, relocation_ft: float, margin_ft: float) -> int:
    """Return −1 for help, +1 for relocation and 0 for an unclear lead."""
    if margin_ft < 0 or not all(map(math.isfinite, (help_ft, relocation_ft, margin_ft))):
        raise ValueError("Distances must be finite and the margin nonnegative")
    gap = relocation_ft - help_ft
    return int(gap > margin_ft) - int(gap < -margin_ft)


def compare_pauses(
    start: Mapping[str, Point],
    first: Mapping[str, Point],
    last: Mapping[str, Point],
    *,
    handler: str,
    screener: str,
    matchups: Mapping[str, str],
    margin_ft: float = 1.0,
) -> Comparison:
    """Keep the same three defender-to-attacker pairs at both pauses.

    The handler and screener's defenders are optional. Additional players are ignored.
    Supply chronological, consistently oriented positions. No temporal inference is made.
    """
    required = {handler, screener, *matchups, *matchups.values()}
    if len(matchups) != 3 or len(required) != 8:
        raise ValueError("Expected three distinct pairs plus a separate handler and screener")
    for frame in (start, first, last):
        if not required.issubset(frame):
            raise ValueError("Missing player in snapshot")
        if any(len(frame[k]) != 2 or not all(map(math.isfinite, frame[k])) for k in required):
            raise ValueError("Expected finite (x, y) points in feet")

    def measure(frame: Mapping[str, Point]) -> Snapshot:
        # Hoop position affects only SINK, which this comparison never reads.
        values = help_measures(dict(start), dict(frame), dict(matchups), handler, screener, (0, 0))
        h, r = values["HELP"], values["RELOC"]
        return Snapshot(h, r, ("help", "unclear", "relocation")[lead(h, r, margin_ft) + 1])

    a, b = measure(first), measure(last)
    clear = "unclear" not in (a.leader, b.leader)
    return Comparison(a, b, a.leader != b.leader if clear else None)
