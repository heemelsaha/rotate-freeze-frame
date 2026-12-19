"""A moving-defender pass screen. Scores measure geometry, not completion odds."""

from __future__ import annotations

import argparse
import json
import math
from importlib.resources import files
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from rotate.screens.chains import OPTIONS, Rule, episodes, link
from rotate.screens.film import ROLES, Row, Screen

Array = NDArray[np.float64]


def positions(frames: list[Row]) -> Array:
    return np.asarray([[f[k] for k in ROLES] for f in frames], dtype=float)


def distances(x: Array) -> Array:
    return np.sqrt(np.sum(x * x, axis=-1))


def estimate(
    x: Array, speed: float = 53.0, release: float = 0.8, reach: float = 1.5
) -> dict[str, Array]:
    """Accept (..., time, 10, 2) feet. Output starts on sample 5."""
    if x.shape[-2:] != (10, 2) or x.ndim < 3 or x.shape[-3] < 6 or not np.isfinite(x).all():
        raise ValueError("Supply consecutive ten-player positions")
    if not all(math.isfinite(a) and a > 0 for a in (speed, release, reach)):
        raise ValueError("Invalid pass assumptions")
    now = x[..., 5:, :, :]
    old = x[..., :-5, :, :]
    h = now[..., 0:1, :]
    target = now[..., 1:5, :]
    delta = target - h
    flight = distances(delta) / speed
    defenders = now[..., None, 5:, :]
    v = (defenders - old[..., None, 5:, :]) * 5
    v = v / np.maximum(1.0, distances(v)[..., None] / 14.0)
    gaps = distances(target[..., None, :] - defenders)
    before = distances(old[..., 1:5, None, :] - old[..., None, 5:, :])
    approach = (before - gaps) * 5.0
    arrival = np.where(approach > 0, np.maximum(gaps - 6, 0) / np.maximum(approach, 1e-12), 2.0)
    pressure = np.where(gaps.min(-1) <= 6, 0, np.minimum(2.0, arrival.min(-1)))
    closest = np.full_like(flight, np.inf)
    for i in range(1, 11):
        t = flight[..., None] * (i / 10)
        point = (h + delta * (i / 10))[..., None, :]
        projected = defenders + v * np.minimum(0.16, t)[..., None]
        surplus = distances(point - projected) - 10 * np.maximum(t - 0.16, 0)
        closest = np.minimum(closest, surplus.min(-1))
    along = np.sum((defenders - h[..., None, :]) * delta[..., None, :], axis=-1)
    along = np.clip(along / np.maximum(1e-12, np.sum(delta * delta, axis=-1)[..., None]), 0, 1)
    static = distances(defenders - h[..., None, :] - along[..., None] * delta[..., None, :]).min(-1)
    return dict(
        gap=gaps.min(-1),
        flight=flight,
        pressure=pressure,
        margin=pressure - flight - release,
        score=1 / (1 + np.exp(np.clip(reach - closest, -50, 50))),
        lane=static,
    )


def mask(e: dict[str, Array], static: bool = False) -> NDArray[np.bool_]:
    path = e["lane"] > 2 if static else e["score"] > 0.5
    return (e["gap"] > 6) & (e["margin"] > 1e-10) & path & (e["flight"] > 0)


def paths(ok: NDArray[np.bool_]) -> tuple[list[Row], list[list[int]]]:
    """Reuse AC1's state machine on the new joint eligibility signal."""
    if ok.ndim != 2 or ok.shape[1] != 4:
        raise ValueError("Expected four receivers")
    rows = [
        {k: {"gap": 7 if yes else 0} for k, yes in zip(OPTIONS, row, strict=True)} for row in ok
    ]
    ws = episodes(rows, Rule(spacing=True))
    return ws, link(ws, 10)


def review(clip: Screen) -> Row:
    stop = min([len(clip.frames), 76, *(clip.pass_frames or [])])
    if stop < 8:
        raise ValueError("Need eight pre-pass samples")
    frames = clip.frames[:stop]
    e = estimate(positions(frames))
    windows, chains = paths(mask(e))
    fixed, static_paths = paths(mask(e, True))
    rows = [
        {k: {name: float(a[t, i]) for name, a in e.items()} for i, k in enumerate(OPTIONS)}
        for t in range(stop - 5)
    ]
    return dict(
        id=clip.id,
        frames=frames,
        windows=windows,
        chains=chains,
        signals=rows,
        fixed=fixed,
        static_paths=static_paths,
    )


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("clips", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--illustrative", action="store_true")
    args = p.parse_args()
    data = [review(Screen.model_validate(r)) for r in json.loads(args.clips.read_text())]
    if not data or len({r["id"] for r in data}) != len(data):
        raise ValueError("Need unique clips")
    payload = json.dumps(
        dict(clips=data, illustrative=args.illustrative), allow_nan=False, separators=(",", ":")
    ).replace("<", r"\u003c")
    template = files("rotate.screens").joinpath("unthrown.html").read_text()
    with args.output.open("x") as stream:
        stream.write(template.replace("__CLIPS__", payload))


if __name__ == "__main__":
    main()
