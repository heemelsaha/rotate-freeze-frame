"""Selective, retrospective calls for the first 0.60 seconds of availability."""

import math

import numpy as np
from numpy.typing import ArrayLike

from rotate.screens.film import Row, Screen
from rotate.screens.resilience import analyze
from rotate.screens.unthrown import Array, estimate, mask, positions


def replay(x: Array, errors: Array, start: int, rho: float, seed: int) -> tuple[Array, Array]:
    """Keep the original opening clock even if the perturbed opening moves."""
    valid = np.isfinite(errors) & (errors >= 0)
    if not valid.any(axis=0).all():
        raise ValueError("Missing error estimates")
    scale = np.nanmedian(np.where(valid, errors, np.nan), axis=0) / math.sqrt(-2 * math.log(0.1))
    z = np.random.default_rng(seed).normal(size=(50, len(x) if rho < 1 else 1, 10, 2))
    if rho < 1:
        for i in range(1, len(x)):
            z[:, i] = rho * z[:, i - 1] + math.sqrt(1 - rho * rho) * z[:, i]
    ok = mask(estimate(x + z * scale[:, None]))
    live = np.zeros((50, 4), dtype=bool)
    empty = []
    for t in range(7, start + 16):
        run = ok[:, t - 7 : t - 4]
        live = (live | run.all(1)) & run.any(1)
        if t >= start:
            empty.append(~live.any(1))
    states = np.column_stack(empty)
    return states[:, :-1].sum(1) / 25, states.any(1).astype(float)


def screen(x: Array, errors: Array, start: int, interrupted: bool, seed: int) -> Row:
    """Require independent agreement under both specified error models."""
    if errors.shape != (len(x), 10) or len(x) != start + 16 or start < 7:
        raise ValueError("Align ten errors per frame through endpoint")
    if not (np.isfinite(errors) & (errors >= 0)).any(axis=0).all():
        return dict(call="unsupported")
    agreements = {}
    for i, (key, rho) in enumerate((("offset", 1.0), ("drift", 0.98))):
        _, events = replay(x, errors, start, rho, seed + i)
        agreements[key] = int((events == interrupted).sum())
    label = "interrupted" if interrupted else "continuous"
    return dict(
        call=label if min(agreements.values()) >= 45 else "review",
        original=label,
        agreement=agreements,
        simulated_interruption={
            k: (n if interrupted else 50 - n) / 50 for k, n in agreements.items()
        },
        draws_per_family=50,
    )


def assess(clip: Screen, errors_ft: ArrayLike, seed: int = 20419) -> Row:
    """Rows of per-role radial 90% error radii in feet, ordered HSABChsabc."""
    result = analyze(clip)
    if result["state"] not in ("continuous", "empty", "restored"):
        return dict(call="unsupported", reason=result["state"])
    start = result["first"]
    end = start + 16
    errors = np.asarray(errors_ft, dtype=float)
    if errors.shape != (len(clip.frames), 10):
        raise ValueError("Supply one row of ten error radii per clip frame")
    return screen(
        positions(clip.frames[:end]), errors[:end], start, result["first_empty"] is not None, seed
    )


def prefix_features(x: Array, end: int) -> Row:
    """Use only the supplied decision prefix. End is inclusive."""
    from rotate.screens.chains import OPTIONS
    from rotate.screens.outlet import live
    from rotate.screens.unthrown import paths

    e = estimate(x[: end + 1])
    ok = mask(e)
    ws, _ = paths(ok)
    if not ws or end != min(w["start"] for w in ws) + 5:
        raise ValueError("Need five intervals after first opening")
    counts = [len(live(ws, t)) for t in range(end - 5, end + 1)]
    if not counts[-1]:
        return {}
    margin = np.minimum.reduce([e["gap"] - 6, e["margin"] / 0.20, (e["score"] - 0.50) / 0.10]).clip(
        -3, 3
    )
    active = [OPTIONS.index(k) for k in live(ws, end)]
    best = max(active, key=lambda i: margin[-1, i])
    fails = int(not ok[-1, best]) + int(not ok[-2:, best].any())
    return dict(
        current=[counts[-1], *sorted(margin[-1])[-2:]],
        history=[margin[-1].max() - margin[-6].max(), fails, np.mean(counts), int(0 in counts)],
    )
