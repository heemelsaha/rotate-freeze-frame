"""Phase 1. One-factor sensitivity and held-game interruption diagnostics."""

import numpy as np
from pass_study import fit, standardize
from selective_study import paired
from window_data import GAMES, load, save

from rotate.screens.unthrown import estimate

GRID = dict(
    space=[4, 5, 7, 8],
    release=[0.5, 0.65, 0.95, 1.1],
    confirm=[1, 2, 4, 5],
    horizon=[10, 12, 13, 17, 18, 20],
    speed=[42.4, 47.7, 58.3, 63.6],
    lag=[3, 4, 7, 10],
)


def signals(x, space=6, release=0.8, speed=53.0, lag=5):
    # Align velocity estimates to each sample, never use a future frame.
    now = x[lag:]
    if not len(now):
        return np.zeros((0, 4), bool), np.empty((0, 4))
    old = x[:-lag]
    if lag == 5:
        e = estimate(x, speed, release)
    else:
        # Transform a pair to the equivalent 5-frame velocity for the lane test.
        back = now + (old - now) * 5 / lag
        pairs = np.stack([back] * 5 + [now], axis=1)
        e = {k: v[:, 0] for k, v in estimate(pairs, speed, release).items()}

    def gaps(z):
        return np.linalg.norm(z[:, 1:5, None] - z[:, None, 5:], axis=-1)

    d = gaps(now)
    rate = (gaps(old) - d) * 25 / lag
    arrival = np.where(rate > 0, np.maximum(d - space, 0) / np.maximum(rate, 1e-12), 2.0)
    time = (
        np.where(d.min(-1) <= space, 0.0, np.minimum(2.0, arrival.min(-1))) - e["flight"] - release
    )
    margin = np.minimum.reduce([e["gap"] - space, time / 0.2, (e["score"] - 0.5) / 0.1])
    return (margin > 0) & (time > 1e-10) & (e["flight"] > 0), margin.clip(-3, 3)


def confirmed(ok, k):
    out = np.zeros_like(ok)
    if len(ok) >= k:
        runs = np.lib.stride_tricks.sliding_window_view(ok, k, axis=0)
        # Most recent unanimous run determines state.
        change = runs.all(-1) | ~runs.any(-1)
        idx = np.maximum.accumulate(np.where(change, np.arange(k, len(ok) + 1)[:, None], 0), 0)
        out[k - 1 :] = np.vstack([np.zeros((1, 4), bool), ok])[idx, np.arange(4)]
    return out


def observe(r, confirm=3, horizon=15, lag=5, **kwargs):
    ok, m = signals(r["x"], lag=lag, **kwargs)
    live = confirmed(ok, confirm)
    count = live.sum(1)
    if not count.any():
        return dict(state="none")
    s = int(np.flatnonzero(count)[0])
    t = s + 5
    end = s + horizon
    state = "early"
    if end < len(count):
        state = "empty" if not count[end] else "restored" if 0 in count[s:end] else "continuous"
    row = dict(state=state, start=s + lag, live=live[s:], stop="pass" if r["passed"] else "other")
    if t < len(count) and count[t]:
        best = max(np.flatnonzero(live[t]), key=lambda i: m[t, i])
        fails = next(j for j in range(confirm) if ok[t - j, best])
        y = 0 in count[t + 1 : end + 1]
        row.update(
            features=[
                count[t],
                *sorted(m[t])[-2:],
                m[t].max() - m[s].max(),
                fails,
                count[s : t + 1].mean(),
                int(0 in count[s : t + 1]),
            ],
            y=int(y),
            unresolved=not y and end >= len(count),
            g=r["g"],
            key=r["key"],
        )
    return row


def metrics(y, p, g):
    order = np.argsort(-p, kind="stable")
    ranks = np.flatnonzero(np.diff(p[order], append=-1))
    tp = y[order].cumsum()[ranks]
    ap = np.diff(tp, prepend=0) @ (tp / (ranks + 1)) / tp[-1] if tp[-1] else None
    bins = np.minimum(9, (p * 10).astype(int))
    calibration = [
        [i, int((bins == i).sum()), p[bins == i].mean(), y[bins == i].mean()]
        for i in np.unique(bins)
    ]
    # Logistic recalibration with finite logits. Report undefined fits explicitly.
    z = np.clip(p, 1e-5, 1 - 1e-5)
    x = np.column_stack([np.ones(len(p)), np.log(z / (1 - z))])
    b = np.zeros(2)
    coef = None
    for _ in range(40):
        q = 1 / (1 + np.exp(-np.clip(x @ b, -30, 30)))
        info = x.T @ (x * (q * (1 - q))[:, None])
        if np.linalg.cond(info) > 1e10:
            break
        step = np.linalg.solve(info, x.T @ (y - q))
        b += step
        if abs(step).max() < 1e-8:
            coef = b
            break
    losses = []
    top = {k: [] for k in (5, 10, 20)}
    for game in GAMES:
        use = g == game
        losses.append(np.mean((y[use] - p[use]) ** 2))
        ranked = y[use][np.argsort(-p[use], kind="stable")]
        for k in top:
            top[k].append([int(ranked[:k].sum()), len(ranked[:k])])
    return dict(
        brier=np.mean(losses),
        folds=losses,
        average_precision=ap,
        calibration=calibration,
        intercept_slope=coef,
        top=top,
        precision={k: sum(a for a, _ in v) / sum(b for _, b in v) for k, v in top.items()},
    )


def evaluate(rows, extra=None):
    x = np.array([r["features"] for r in rows])
    y = np.array([r["y"] for r in rows], float)
    g = np.array([r["g"] for r in rows])
    models = {}
    for name, cols in dict(
        mean=[],
        geometry=[0, 1, 2],
        run=[0, 1, 2, 4],
        without_run=[0, 1, 2, 3, 5, 6],
        history=list(range(7)),
    ).items():
        p = np.empty(len(y))
        for game in GAMES:
            train = g != game
            z = standardize(x[:, cols], train)
            b = fit(z[train], y[train], 10)
            p[~train] = (b[0] + z[~train] @ b[1:]).clip(0, 1)
        models[name] = metrics(y, p, g)
    for name, p in (extra or {}).items():
        models[name] = metrics(y, p, g)
    for v in models.values():
        v["skill"] = 1 - v["brier"] / models["mean"]["brier"]
        a, b = [np.array(u["folds"]) for u in (v, models["geometry"])]
        v["vs_geometry"] = paired(a, b)
        v["omit_one_delta"] = [np.delete(a - b, i).mean() for i in range(len(a))]
    return models


def sweep(data):
    reports = {}
    base = None
    for name, kw in [("reference", {})] + [
        (f"{k}={v}", {k: v}) for k, vs in GRID.items() for v in vs
    ]:
        sample = [observe(r, **kw) for r in data]
        labels = np.array([a["state"] for a in sample])
        if base is None:
            base = labels
        both = ~np.isin(base, ["none", "early"]) & ~np.isin(labels, ["none", "early"])
        counts = {
            k: int((labels == k).sum())
            for k in ("none", "early", "empty", "restored", "continuous")
        }
        rows = [r for r in sample if "y" in r]
        reports[name] = dict(
            counts=counts,
            common=both.sum(),
            changed=((base != labels) & both).sum(),
            interruption_flips=(((base == "continuous") != (labels == "continuous")) & both).sum(),
            hidden=counts["restored"] / (counts["continuous"] + counts["restored"]),
            recovered=counts["restored"] / (counts["restored"] + counts["empty"]),
            n=len(rows),
            events=sum(r["y"] for r in rows),
            early=sum(r["unresolved"] for r in rows),
            models=evaluate(rows),
        )
        if name == "reference":
            a = reports[name]
            if (counts["restored"], counts["continuous"], a["n"], a["events"], a["early"]) != (
                25,
                453,
                609,
                74,
                81,
            ) or abs(a["models"]["history"]["brier"] - 0.06709) > 0.000005:
                raise ValueError(str(a)[:350])
            a["resolved"] = evaluate([r for r in rows if not r["unresolved"]])
        print(name, round(reports[name]["hidden"], 4), flush=True)
    save("sweep", reports)


if __name__ == "__main__":
    sweep(load())
