import math
from typing import Any

from rotate.screens.measure import derived
from rotate.screens.summary import Rows


def eligible(
    rows: Rows, offset: int, *, detected: bool = False, no_early_pass: bool = False
) -> Rows:
    """Picks measurable at ``offset`` frames with no terminal event or new pick before it.

    Returns copies carrying the derived measures for that offset.
    """
    out: Rows = []
    for row in rows:
        start, at = row["states"].get("0"), row["states"].get(str(offset))
        if not row["usable"] or start is None or at is None:
            continue
        if row["frames_to_next"] is not None and row["frames_to_next"] < offset:
            continue
        if detected and not (start["detected"] and at["detected"]):
            continue
        first_pass = row["frames_to_first_pass"]
        if no_early_pass and first_pass is not None and first_pass < offset:
            continue
        out.append(row | derived(start, at))
    return out


def _numbers_differ(a: Any, b: Any, tolerance: float) -> bool:
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() != b.keys() or any(_numbers_differ(a[k], b[k], tolerance) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) != len(b) or any(
            _numbers_differ(x, y, tolerance) for x, y in zip(a, b, strict=True)
        )
    if isinstance(a, float) and isinstance(b, float):
        return (
            not math.isfinite(a)
            or not math.isfinite(b)
            or abs(a - b) > tolerance * max(1.0, abs(a), abs(b))
        )
    return type(a) is not type(b) or bool(a != b)
