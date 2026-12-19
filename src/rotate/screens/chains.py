"""Confirmed, pre-pass opportunity sequences in ten-player half-court clips."""

import math
from dataclasses import dataclass

from rotate.screens.advantage import DEFENCE, AdvantageWindow
from rotate.screens.film import Row, Screen

OPTIONS = "SABC"


@dataclass(frozen=True)
class Rule:
    radius: float = 6
    lane: float = 2
    delay: int = 10
    spacing: bool = False
    trim: bool = False

    def __post_init__(self) -> None:
        if (
            type(self.delay) is not int
            or self.delay < 1
            or not math.isfinite(self.lane)
            or self.lane < 0
        ):
            raise ValueError("Invalid timing or lane width")
        AdvantageWindow(self.radius)


def clearance(f: Row, k: str, trim: float = 0) -> float:
    """Distance in feet to the finite handler-to-receiver segment."""
    x, y = f["H"]
    dx, dy = f[k][0] - x, f[k][1] - y
    length = dx * dx + dy * dy
    if length == 0:
        return 0

    def distance(d: str) -> float:
        u, v = f[d][0] - x, f[d][1] - y
        t = min(1.0, max(trim / math.sqrt(length), (u * dx + v * dy) / length))
        return math.hypot(u - t * dx, v - t * dy)

    return min(map(distance, DEFENCE))


def motion(before: Row, now: Row, k: str) -> tuple[float, float]:
    """Average both movement orders. Positive values mean separation increased."""

    def gap(a: Row, b: Row) -> float:
        return min(math.dist(a[k], b[d]) for d in DEFENCE)

    start, end = gap(before, before), gap(now, now)
    receiver = (gap(now, before) - start + end - gap(before, now)) / 2
    return receiver, end - start - receiver


def signals(frames: list[Row], radius: float = 6) -> list[Row]:
    model = AdvantageWindow(radius)
    out = []
    for t in range(5, len(frames)):
        hist = frames[t - 5 : t + 1]
        row = {}
        for k in OPTIONS:
            # AW1 calls the first off-screen candidate A. Only its position is read.
            view = hist if k != "S" else [dict(f, A=f["S"]) for f in hist]
            e = model.estimate(view, "A" if k == "S" else k)
            row[k] = dict(
                gap=e["gap"],
                fits=e["fits"],
                lane=clearance(hist[-1], k),
                interior=clearance(hist[-1], k, 3),
                margin=e["margin"],
            )
        out.append(row)
    return out


def episodes(rows: list[Row], rule: Rule) -> list[Row]:
    """Three-sample confirmation. Initial, left-censored openings cannot be successors."""
    result = []
    for k in OPTIONS:
        active = None
        run = 0
        previous = None
        seen_closed = False
        for t, row in enumerate(rows, 5):
            x = row[k]
            ok = x["gap"] > rule.radius and (
                rule.spacing
                or (
                    x["fits"]
                    and (not rule.lane or x["interior" if rule.trim else "lane"] > rule.lane)
                )
            )
            run = run + 1 if previous == ok else 1
            previous = ok
            if run != 3 or (ok and active is not None):
                continue
            if ok:
                active = dict(role=k, start=t, end=None, fresh=seen_closed)
                result.append(active)
            else:
                seen_closed = True
                if active is not None:
                    active["end"] = t
                    active = None
    return sorted(result, key=lambda w: (w["start"], OPTIONS.index(w["role"])))


def link(windows: list[Row], delay: int) -> list[list[int]]:
    """Partition chronological episodes into disjoint paths, including singles."""
    paths: list[list[int]] = []
    for i, w in enumerate(windows):
        choices = []
        if w["fresh"]:
            for path in paths:
                last = windows[path[-1]]
                end = last["end"]
                if end is not None and last["role"] != w["role"] and 0 < w["start"] - end <= delay:
                    choices.append((end, -OPTIONS.index(last["role"]), path))
        if choices:
            max(choices)[2].append(i)
        else:
            paths.append([i])
    return paths


DEFAULT = Rule()


def analyze(clip: Screen, rule: Rule = DEFAULT) -> Row:
    stop = min([len(clip.frames), 76, *(clip.pass_frames or [])])
    if stop < 8:
        raise ValueError("Need eight consecutive pre-pass samples")
    frames = clip.frames[:stop]
    rows = signals(frames, rule.radius)
    windows = episodes(rows, rule)
    return dict(
        id=clip.id, frames=frames, windows=windows, chains=link(windows, rule.delay), signals=rows
    )


def main() -> None:
    import argparse
    import json
    from importlib.resources import files
    from pathlib import Path

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("clips", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--illustrative", action="store_true")
    args = p.parse_args()
    data = [analyze(Screen.model_validate(r)) for r in json.loads(args.clips.read_text())]
    if not data or len({r["id"] for r in data}) != len(data):
        raise ValueError("Need unique clip IDs")
    payload = json.dumps(
        dict(clips=data, illustrative=args.illustrative), allow_nan=False, separators=(",", ":")
    ).replace("<", r"\u003c")
    template = files("rotate.screens").joinpath("chains.html").read_text()
    with args.output.open("x") as stream:
        stream.write(template.replace("__CLIPS__", payload))


if __name__ == "__main__":
    main()
