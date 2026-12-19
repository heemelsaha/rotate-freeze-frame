"""Track simultaneous passing options before the first pass. Frames are zero-based."""

import argparse
import json
from pathlib import Path

from rotate.screens.chains import OPTIONS
from rotate.screens.film import Row, Screen
from rotate.screens.unthrown import Array, estimate, mask, paths, positions

LABELS = ("lost", "covered", "active", "stopped")


def live(windows: list[Row], frame: int) -> list[str]:
    return [
        w["role"] for w in windows if w["start"] <= frame and (w["end"] is None or frame < w["end"])
    ]


def snapshot(windows: list[Row], estimates: Row) -> Row:
    """Only information available at the first confirmation enters the predictors."""
    if not windows:
        raise ValueError("No confirmed opening")
    start = min(w["start"] for w in windows)
    ids = [
        i
        for i, k in enumerate(OPTIONS)
        if any(w["start"] == start and w["role"] == k for w in windows)
    ]

    def val(name: str, i: int) -> float:
        return float(estimates[name][start - 5, i])

    ids.sort(key=lambda i: (-val("margin", i), -val("score", i)))
    first = ids[0]
    return dict(
        start=start,
        role=OPTIONS[first],
        backups=[OPTIONS[i] for i in ids[1:]],
        features=[val(k, first) for k in ("gap", "flight", "pressure", "margin", "score")]
        + [len(ids) - 1, val("margin", ids[1]) if len(ids) > 1 else 0.0],
    )


def trace(windows: list[Row], opening: Row, stop: int, delay: int = 15) -> Row:
    """stop is exclusive. Expiry is scored even if follow-up ends early."""
    start = opening["start"]
    if stop <= start or delay <= 0:
        raise ValueError("Invalid observation interval")
    end = next(w["end"] for w in windows if w["start"] == start and w["role"] == opening["role"])
    horizon = start + delay
    expired = end is not None and end < stop and end <= horizon
    at_loss = live(windows, end) if expired else None
    at_horizon = live(windows, horizon) if horizon < stop else None
    state = (
        ("covered" if at_loss else "lost")
        if expired
        else ("active" if horizon < stop else "stopped")
    )
    return dict(
        state=state, expiry=end if expired else None, at_expiry=at_loss, at_horizon=at_horizon
    )


def diagnose(x: Array, delay: int, speed: float, release: float) -> Row:
    """Recompute all confirmations. Keep the failed checks for each confirming frame."""
    e = estimate(x, speed=speed, release=release)
    ws, _ = paths(mask(e))
    if not ws:
        return dict(state="no_opening")
    first = snapshot(ws, e)
    first.pop("features")
    result = trace(ws, first, len(x), delay)
    expiry = result["expiry"]
    if expiry is not None:
        j = OPTIONS.index(first["role"])
        result["failed_checks"] = []
        for t in range(expiry - 2, expiry + 1):
            idx = (t - 5, j)
            reasons = {
                "space": e["gap"][idx] <= 6,
                "lane": e["score"][idx] <= 0.5,
                "time": e["margin"][idx] <= 1e-10,
                "flight": e["flight"][idx] <= 0,
            }
            result["failed_checks"].append(
                dict(frame=t, checks=[k for k, v in reasons.items() if v])
            )
    return dict(**first, **result)


def stress(x: Array, delay: int = 15) -> Row:
    """One assumption at a time. Agreement concerns the call and opening, not exact expiry time."""
    base = diagnose(x, delay, 53, 0.8)
    variants = {}
    for speed, release in ((48, 0.8), (58, 0.8), (53, 0.7), (53, 0.9)):
        r = diagnose(x, delay, speed, release)
        variants[f"{speed}ft_s_{release}s"] = {
            k: r.get(k) for k in ("state", "role", "start", "expiry")
        }
    base["variants"] = variants
    base["consistent"] = all(
        all(r[k] == base.get(k) for k in ("state", "role", "start")) for r in variants.values()
    )
    return base


def inspect(clip: Screen, delay: int = 15) -> Row:
    """Return a film cue and available alternatives. No player ratings or recommendations."""
    if delay not in (10, 15, 20):
        raise ValueError("Select 10, 15 or 20 frames")
    stop = min([76, len(clip.frames), *(clip.pass_frames or [])])
    if stop < 8:
        return dict(id=clip.id, state="insufficient_history")
    return dict(id=clip.id, **stress(positions(clip.frames[:stop]), delay))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clips", type=Path)
    parser.add_argument("--frames", type=int, choices=[10, 15, 20], default=15)
    args = parser.parse_args()
    data = json.loads(args.clips.read_text())
    print(json.dumps([inspect(Screen.model_validate(c), args.frames) for c in data], indent=2))


if __name__ == "__main__":
    main()
