"""Phase 4. Competing exits and recurrent gaps in 40 ms steps."""

import numpy as np
from window_data import GAMES, load, save
from window_sweep import evaluate, observe

from rotate.screens.outlet import snapshot
from rotate.screens.unthrown import OPTIONS, estimate, mask, paths

STATES = ("original", "alternative", "empty", "recovered", "pass", "other")
EMPTY = 2


def trajectory(r, a):
    e = estimate(r["x"])
    ws, _ = paths(mask(e))
    first = OPTIONS.index(snapshot(ws, e)["role"])
    after = False
    seq = []
    for live in a["live"][:16]:
        if not live.any():
            after = True
            seq.append(EMPTY)
        else:
            seq.append(3 if after else 0 if live[first] else 1)
    if len(seq) < 16:
        seq.append(STATES.index(a["stop"]))
    return seq


def transitions(samples):
    counts = np.zeros((10, 4, 6))
    for seq in samples:
        for i, (a, b) in enumerate(zip(seq[5:-1], seq[6:], strict=True)):
            counts[i, a, b] += 1
    allowed = np.array(
        [[1, 1, 1, 0, 1, 1], [1, 1, 1, 0, 1, 1], [0, 0, 1, 1, 1, 1], [0, 0, 1, 1, 1, 1]]
    )
    pooled = counts.sum(0) + 0.5 * allowed
    pooled /= pooled.sum(1, keepdims=True)
    result = np.tile(np.eye(6), (10, 1, 1))
    rates = counts + 50 * pooled
    result[:, :4] = rates / rates.sum(-1, keepdims=True)
    return result


def forecast(m, start):
    # Absorb at first loss for incidence. Keep the original process for occupancy.
    v = np.eye(6)[start]
    living = v.copy()
    gaps = []
    duration = 0.0
    recovery = 0.0
    for step in m:
        duration += v[EMPTY] * 0.04
        v = v @ step
        living = living @ step
        gaps.append(living[EMPTY])
        living[EMPTY] = 0
    # A newly empty play may recover or stop. Integrate from each first loss.
    for i, p in enumerate(gaps):
        empty = p
        for step in m[i + 1 :]:
            recovery += empty * step[EMPTY, 3]
            empty *= step[EMPTY, EMPTY]
    return dict(
        gap=sum(gaps),
        gap_200ms=sum(gaps[:5]),
        recover=recovery,
        expected_empty_seconds=duration,
        end=v,
    )


def softmax(logits):
    exp = np.exp(logits - logits.max(axis=-1, keepdims=True))
    return exp / exp.sum(axis=-1, keepdims=True)


def conditioned(train, test, base):
    """Regularized tilts of the transition odds using only landmark information."""
    x = np.array([a["features"] for a in train + test])
    mu = x[: len(train)].mean(0)
    sd = x[: len(train)].std(0)
    z = (x - mu) / np.where(sd > 1e-9, sd, 1)
    matrices = np.repeat(base[None], len(test), axis=0)
    for state in range(4):
        dest = np.flatnonzero(base[0, state] > 0)
        records = [
            (i, t, b)
            for i, r in enumerate(train)
            for t, (a, b) in enumerate(zip(r["seq"][5:-1], r["seq"][6:], strict=True))
            if a == state
        ]
        if not records:
            continue
        idx, step, target = np.array(records).T
        design = z[idx]
        y = target[:, None] == dest
        offset = np.log(base[:, state][:, dest])
        w = np.zeros((z.shape[1], len(dest)))
        for _ in range(25):
            p = softmax(offset[step] + design @ w)
            grad = design.T @ (p - y) + 25 * w
            cov = p[:, :, None] * (np.eye(len(dest)) - p[:, None, :])
            h = np.einsum("ni,nj,nab->iajb", design, design, cov, optimize=True)
            update = np.linalg.solve(h.reshape(w.size, w.size) + 25 * np.eye(w.size), grad.ravel())
            loss = -np.log(p[y]).sum() + 12.5 * (w * w).sum()
            for j in range(32):
                candidate = w - update.reshape(w.shape) * 0.5**j
                logits = offset[step] + design @ candidate
                nll = (np.logaddexp.reduce(logits, axis=1) - logits[y]).sum()
                if nll + 12.5 * (candidate * candidate).sum() <= loss + 1e-9:
                    w = candidate
                    break
            else:
                raise ArithmeticError("No descent step")
            if abs(update).max() < 1e-8:
                break
        else:
            raise ArithmeticError("Transition fit did not converge")
        prob = softmax(offset[None] + (z[len(train) :] @ w)[:, None])
        for i, d in enumerate(dest):
            matrices[:, :, state, d] = prob[:, :, i]
    return matrices


def main():
    rows = []
    for r in load():
        a = observe(r)
        if "y" in a:
            a["seq"] = trajectory(r, a)
            rows.append(a)
    predictions = []
    folds = {}
    dynamic = {}
    for game in GAMES:
        train = [a for a in rows if a["g"] != game]
        matrix = transitions([a["seq"] for a in train])
        test = [a for a in rows if a["g"] == game]
        for r, m in zip(test, conditioned(train, test, matrix), strict=True):
            dynamic[r["key"]] = forecast(m, r["seq"][5])
        folds[game] = dict(matrix=matrix, risks=[forecast(matrix, i) for i in (0, 1, 3)])
    for a in rows:
        seq = a["seq"]
        if (EMPTY in seq[6:]) != bool(a["y"]):
            raise ValueError("Target mismatch")
        predictions.append(forecast(folds[a["g"]]["matrix"], seq[5]))
    metrics = evaluate(
        rows,
        dict(
            conditional=np.array([dynamic[r["key"]]["gap"] for r in rows]),
            multistate=np.array([r["gap"] for r in predictions]),
        ),
    )
    print({k: v["brier"] for k, v in metrics.items()})
    save(
        "states",
        dict(
            states=STATES,
            conditional_mean={
                k: np.mean([p[k] for p in dynamic.values()], axis=0) for k in predictions[0]
            },
            folds=folds,
            metrics=metrics,
            mean_forecast={k: np.mean([p[k] for p in predictions], axis=0) for k in predictions[0]},
        ),
    )


if __name__ == "__main__":
    main()
