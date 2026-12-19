"""Repeatability of early last-outlet flags. This is a retrospective film tool."""

import argparse
import json
from importlib.resources import files
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from rotate.screens.chains import OPTIONS
from rotate.screens.film import ROLES, Row, Screen
from rotate.screens.outlet import LABELS, snapshot
from rotate.screens.unthrown import Array, estimate, mask, paths, positions

Ints = NDArray[np.int64]


def events(x: Array) -> tuple[Ints, Ints, Ints]:
    """Return first frame, receiver index and loss frame (-1 when unavailable)."""
    if x.ndim != 4 or not 8 <= x.shape[1] <= 26:
        raise ValueError("Expected batches of 8 to 26 consecutive tracking frames")
    e = estimate(x)
    ok = mask(e)
    opened = ok[:, 2:] & ok[:, 1:-1] & ok[:, :-2]
    closed = ~(ok[:, 2:] | ok[:, 1:-1] | ok[:, :-2])
    t = np.arange(opened.shape[1])[None, :, None] + 7
    n = np.arange(len(x))
    valid = opened.any(2)
    first = valid.argmax(1)
    exists = valid.any(1)
    candidates = opened[n, first]
    margin = np.where(candidates, e["margin"][n, first + 2], -np.inf)
    choices = candidates & (margin == margin.max(1, keepdims=True))
    role = np.where(choices, e["score"][n, first + 2], -np.inf).argmax(1)
    start = np.where(exists, first + 7, -1)
    end = np.where(closed[n, :, role] & (t[0, :, 0] > start[:, None]), t[0, :, 0], 100).min(1)
    last_on = np.where(opened & (t <= end[:, None, None]), t, -1).max(1)
    last_off = np.where(closed & (t <= end[:, None, None]), t, -1).max(1)
    lost = exists & (end <= start + 15) & ~(last_on > last_off).any(1)
    return start, np.where(exists, role, -1), np.where(lost, end, -1)


def draws(x: Array, radii: Array, count: int, rho: float, seed: int) -> tuple[Ints, Ints, Ints]:
    """Radii in feet, one assumed radial 90th percentile per player."""
    if radii.shape != (10,) or not np.isfinite(radii).all() or (radii < 0).any():
        raise ValueError("Need ten finite nonnegative player radii in feet")
    if not 1 <= count <= 1000 or not 0 <= rho <= 1 or x.ndim != 3:
        raise ValueError("Invalid draw configuration")
    rng = np.random.default_rng(seed)
    z = rng.normal(size=(count, 1 if rho == 1 else len(x), 10, 2))
    if rho < 1:
        for j in range(1, len(x)):
            z[:, j] = rho * z[:, j - 1] + np.sqrt(1 - rho * rho) * z[:, j]
    return events(x + z * (radii / np.sqrt(-2 * np.log(0.1)))[:, None])


def measure(x: Array, radii: Array, count: int, seed: int, original: int) -> Row:
    families = {}
    for i, (name, rho) in enumerate((("offset", 1.0), ("drift", 0.98))):
        start, role, end = draws(x, radii, count, rho, seed * 2 + i)
        eligible = (start >= 0) & (start <= 10)
        loss = eligible & (end >= 0)
        families[name] = dict(
            rate=float(loss.mean()),
            same=float((loss & (role == original)).mean()),
            unavailable=float((~eligible).mean()),
        )
    return dict(support=(families["offset"]["rate"] + families["drift"]["rate"]) / 2, **families)


def review(clip: Screen, radii: Array, seed: int = 1701) -> Row:
    """Use externally estimated error radii in HSABChsabc order. Never infer missing errors."""
    stop = min([26, len(clip.frames), *(clip.pass_frames or [])])
    if stop < 8:
        return dict(id=clip.id, state="insufficient_history")
    x = positions(clip.frames[:stop])
    s, k, t = events(x[None])
    if not 0 <= s[0] <= 10:
        return dict(id=clip.id, state="no_early_opening")
    return dict(
        id=clip.id,
        first=int(s[0]),
        role=OPTIONS[int(k[0])],
        loss_frame=int(t[0]) if t[0] >= 0 else None,
        state="retrospective",
        **measure(x, radii, 64, seed, int(k[0])),
    )


def prefix(e: Row, first: Row) -> list[float]:
    t = first["start"] - 5
    j = OPTIONS.index(first["role"])
    recent = slice(t - 2, t + 1)
    surplus = np.minimum.reduce(
        [e["gap"][recent] - 6, e["margin"][recent] / 0.2, (e["score"][recent] - 0.5) / 0.1]
    )
    rival = np.delete(surplus.min(0), j).max()
    return (
        list(first["features"][:6])
        + [float(np.clip(rival, -3, 3))]
        + [float(e[k][t, j] - e[k][t - 2, j]) for k in ("margin", "score")]
    )


def forecast(clip: Screen, model: str = "expanded") -> Row:
    """Frozen full-development fit. Only the original confirmation prefix is scored."""
    if model not in ("count", "expanded"):
        raise ValueError("Unsupported model")
    stop = min([76, len(clip.frames), *(clip.pass_frames or [])])
    if stop < 8:
        return dict(id=clip.id, state="insufficient_history")
    e = estimate(positions(clip.frames[:stop]))
    ws, _ = paths(mask(e))
    if not ws:
        return dict(id=clip.id, state="no_opening")
    a = snapshot(ws, e)
    params = json.loads(files("rotate.screens").joinpath("rs1.json").read_text())[model]
    v = np.array(prefix(e, a)[: len(params["center"])])
    z = (v - params["center"]) / params["scale"]
    logits = np.r_[1.0, z] @ np.array(params["beta"])
    pr = np.exp(logits - logits.max())
    return dict(
        id=clip.id,
        state="forecast",
        model=model,
        first=a["start"],
        role=a["role"],
        probabilities=dict(zip(LABELS, (pr / pr.sum()).tolist(), strict=True)),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clips", type=Path)
    parser.add_argument(
        "--radii", nargs=10, type=float, required=False, help=f"Feet, order {ROLES}"
    )
    parser.add_argument("--forecast", choices=["expanded", "count"])
    args = parser.parse_args()
    if args.forecast:
        if args.radii is not None:
            parser.error("Retrospective radii do not enter the forecast")
        predictions = [
            forecast(Screen.model_validate(c), args.forecast)
            for c in json.loads(args.clips.read_text())
        ]
        print(
            json.dumps(
                sorted(predictions, key=lambda r: -r.get("probabilities", {}).get("lost", -1)),
                indent=2,
            )
        )
        return
    if args.radii is None:
        parser.error("Choose --forecast or supply --radii")
    records = [
        review(Screen.model_validate(item), np.array(args.radii, dtype=float))
        for item in json.loads(args.clips.read_text())
    ]
    print(json.dumps(sorted(records, key=lambda r: -r.get("support", -1)), indent=2))


if __name__ == "__main__":
    main()
