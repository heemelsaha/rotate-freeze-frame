"""Phase 3. Acceleration-limited interception scenarios on observed pass attempts."""

import numpy as np
from pass_study import attempts, fit, read, standardize
from window_data import GAMES, data_root, save
from window_sweep import metrics

from rotate.screens.unthrown import distances, estimate


def bounded(v, cap):
    return v / np.maximum(1, distances(v)[..., None] / cap)


def arrival(delta, velocity, reaction=0.16, accel=18.0, cap=16.0, reach=1.5):
    """Optimistic arrival bound along the line to a fixed point, seconds."""
    if (
        not np.isfinite([reaction, accel, cap, reach]).all()
        or min(accel, cap) <= 0
        or min(reaction, reach) < 0
    ):
        raise ValueError("Bad movement parameters")
    v = bounded(velocity, cap)
    vv = (v * v).sum(-1)
    dot = (delta * v).sum(-1)
    c = (delta * delta).sum(-1) - reach**2
    disc = dot**2 - vv * c
    crossing = (dot - np.sqrt(np.maximum(disc, 0))) / np.maximum(vv, 1e-12)
    early = (disc >= 0) & (dot > 0) & (crossing <= reaction)
    after = delta - v * reaction
    d = distances(after)
    u = (after * v).sum(-1) / np.maximum(1e-12, d)
    need = np.maximum(d - reach, 0)
    to_cap = (cap - u) / accel
    covered = (cap + u) * to_cap / 2
    dt = np.where(
        need <= covered,
        (np.sqrt(u * u + 2 * accel * need) - u) / accel,
        to_cap + (need - covered) / cap,
    )
    return np.where(c <= 0, 0, np.where(early, crossing, reaction + dt))


def motion(x, speed=53.0, reaction=0.16, accel=18.0, lead=True):
    """Last observed frame only. Never use the actual pass target."""
    if (
        x.shape[-2:] != (10, 2)
        or x.shape[-3] < 6
        or not np.isfinite(x).all()
        or not np.isfinite(speed)
        or speed <= 14
    ):
        raise ValueError("Need valid prefixes and speed above receiver cap")
    now = x[..., -1, :, :]
    v = bounded((now - x[..., -6, :, :]) * 5, 14.0)
    h = now[..., :1, :]
    offset = now[..., 1:5, :] - h
    rv = v[..., 1:5, :] * lead
    b = (offset * rv).sum(-1)
    a = speed**2 - (rv * rv).sum(-1)
    flight = (b + np.sqrt(b * b + a * (offset * offset).sum(-1))) / a
    dest = now[..., 1:5, :] + flight[..., None] * rv
    inbound = (abs(dest) <= [46, 24.7]).all(-1) & (flight > 0)
    defenders = now[..., None, 5:, :]
    dv = v[..., None, 5:, :]
    m = np.full_like(flight, np.inf)
    for f in np.arange(1, 21) / 20:
        loc = h + f * (dest - h)
        intercept = arrival(loc[..., None, :] - defenders, dv, reaction, accel)
        m = np.minimum(m, intercept.min(-1) - flight * f)
    return dict(seconds=m, valid=inbound, catch=dest, flight=flight)


def main():
    root = data_root()
    data = []
    exclusions = {}
    for game in GAMES:
        events, frames, canon, _ = read(root, game)
        rows, exclusions[game] = attempts(events, frames, canon)
        data.extend((x, y, game) for x, y in rows)
    x, y, g = map(np.asarray, zip(*data, strict=True))
    z = estimate(x)["score"][:, 0].mean(1)
    inputs = {"mean": np.empty((len(y), 0)), "original": z[:, None]}
    outside = {}
    for name, kwargs in dict(
        motion={},
        static_target=dict(lead=False),
        instant=dict(reaction=0),
        slow=dict(reaction=0.28),
        lower_accel=dict(accel=12),
        higher_accel=dict(accel=24),
    ).items():
        result = motion(x, **kwargs)
        valid = result["valid"]
        outside[name] = int((~valid).sum())
        margin = np.where(valid, result["seconds"].clip(-1, 1), -1)
        inputs[name] = np.column_stack([margin.mean(1), valid.mean(1)])
    inputs["combined"] = np.column_stack([z, inputs["motion"]])
    scores = {}
    for name, features in inputs.items():
        p = np.zeros(len(g))
        for game in GAMES:
            train = g != game
            a = standardize(features, train)
            b = fit(a[train], y[train], 10)
            p[~train] = (b[0] + a[~train] @ b[1:]).clip(0, 1)
        scores[name] = metrics(y, p, g)
        print(name, scores[name]["brier"])
    save(
        "motion",
        dict(
            scores=scores,
            invalid_targets=outside,
            n=len(g),
            failures=int((1 - y).sum()),
            excluded=exclusions,
        ),
    )


if __name__ == "__main__":
    main()
