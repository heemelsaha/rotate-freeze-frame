"""Measure uninterrupted access, interruption length and return without future imputation."""

import argparse
import json
from itertools import groupby
from pathlib import Path

import numpy as np

from rotate.screens.chains import OPTIONS
from rotate.screens.film import ROLES, Row, Screen
from rotate.screens.outlet import live, snapshot, trace
from rotate.screens.unthrown import Array, estimate, mask, paths, positions


def timeline(windows: list[Row], start: int, stop: int, frames: int = 15) -> Row:
    """Each elapsed interval is assigned the state at its left endpoint."""
    if frames < 1 or not 0 <= start < stop or not live(windows, start):
        raise ValueError("Need an observed opening and a positive horizon")
    counts = [len(live(windows, t)) for t in range(start, min(stop, start + frames + 1))]
    complete = len(counts) == frames + 1
    gaps = [sum(1 for _ in group) for k, group in groupby(counts[:-1]) if not k]
    first = counts.index(0) if 0 in counts else None
    state = "continuous" if first is None else "restored" if counts[-1] else "empty"
    return dict(
        state=state if complete else "incomplete",
        counts=counts,
        first_empty=None if first is None else start + first,
        observed_seconds=(len(counts) - 1) / 25,
        empty_seconds=sum(gaps) / 25,
        longest_seconds=max(gaps, default=0) / 25,
        multiple_seconds=sum(k >= 2 for k in counts[:-1]) / 25,
    )


def recovery(windows: list[Row], role: str, loss: int, stop: int, frames: int = 15) -> Row:
    if (
        role not in OPTIONS
        or len(role) != 1
        or frames < 1
        or not 0 <= loss < stop
        or live(windows, loss)
    ):
        raise ValueError("Need an observed empty frame and a receiver")
    for t in range(loss + 1, min(stop, loss + frames + 1)):
        roles = live(windows, t)
        if roles:
            kind = "different" if role not in roles else "same" if len(roles) == 1 else "both"
            return dict(state=kind, seconds=(t - loss) / 25, roles=roles)
    return dict(state="absent" if loss + frames < stop else "stopped", seconds=None, roles=[])


def movement(x: Array, role: str, loss: int) -> Row:
    """What breaks the original three-sample run when movement is removed?"""
    if not 10 <= loss < len(x) or role not in OPTIONS or len(role) != 1:
        raise ValueError("Invalid expiry")
    # Only the last eight samples enter the three estimates, including velocity history.
    seq = x[loss - 7 : loss + 1]
    cases = np.repeat(seq[None], 8, axis=0)
    for i in range(5):
        cases[i + 1, -3:, i + 5] = seq[-4, i + 5]
    cases[6, -3:, 5:] = seq[-4, 5:]
    cases[7, -3:, :5] = seq[-4, :5]
    flags = mask(estimate(cases))[:, :, OPTIONS.index(role)].any(1)
    if flags[0]:
        raise ValueError("Original expiry not confirmed")
    return dict(
        single=[ROLES[i + 5] for i in range(5) if flags[i + 1]],
        defence=bool(flags[6]),
        attack=bool(flags[7]),
    )


def analyze(clip: Screen, frames: int = 15) -> Row:
    """Retrospective review. Early stops stay visible in both time scales."""
    if frames not in (10, 15, 20):
        raise ValueError("Choose 10, 15 or 20 frames")
    n = min([76, len(clip.frames), *(clip.pass_frames or [])])
    if n < 8:
        return dict(id=clip.id, state="insufficient_history")
    x = positions(clip.frames[:n])
    e = estimate(x)
    ws, _ = paths(mask(e))
    if not ws:
        return dict(id=clip.id, state="no_opening")
    first = snapshot(ws, e)
    loss = trace(ws, first, n, frames)
    result = timeline(ws, first["start"], n, frames)
    result.update(id=clip.id, first=first["start"], role=first["role"], original=loss["state"])
    if loss["state"] == "lost":
        t = loss["expiry"]
        result.update(
            recovery={str(h): recovery(ws, first["role"], t, n, h) for h in (5, 10, 15)},
            movement=movement(x, first["role"], t),
        )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clips", type=Path)
    parser.add_argument("--frames", type=int, default=15, choices=(10, 15, 20))
    a = parser.parse_args()
    print(
        json.dumps(
            [analyze(Screen.model_validate(c), a.frames) for c in json.loads(a.clips.read_text())],
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
