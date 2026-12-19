"""Phase 6. Lock the development fit and score a separately authorized panel."""

import hashlib
import json

import numpy as np
from pass_study import fit
from selective_study import paired
from window_data import GAMES, ROOT, WORK, load
from window_sweep import observe

FILES = ["scripts/window_" + s + ".py" for s in ("data", "sweep", "freeze")] + [
    "src/rotate/screens/unthrown.py",
    "scripts/selective_study.py",
    "scripts/pass_study.py",
    "artifacts/manifests/aw1-inputs.json",
    "uv.lock",
]


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, allow_nan=False).encode()).hexdigest()


def sources():
    return {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in FILES}


def freeze(rows):
    sample = [a for r in rows if "features" in (a := observe(r))]
    x = np.array([a["features"] for a in sample])
    y = np.array([a["y"] for a in sample])
    models = {}
    for name, n in (("mean", 0), ("geometry", 3), ("history", 7)):
        z = x[:, :n]
        sd = np.where(z.std(0) > 1e-9, z.std(0), 1.0)
        b = fit((z - z.mean(0)) / sd, y, 10)
        models[name] = dict(
            intercept=float(b[0] - z.mean(0) @ (b[1:] / sd)), beta=(b[1:] / sd).tolist()
        )
    signatures = sorted(digest(r["x"].tolist()) for r in rows)
    return dict(
        models=models,
        files=sources(),
        excluded=list(GAMES),
        signatures=signatures,
        protocol="WT1 consecutive pre-pass feet HSABChsabc 25Hz, OR2 observed gap",
        criterion="history minus geometry upper descriptive paired bound <0, wins >=5/7",
    )


def evaluate_external(frozen, lock, panel, pins):
    """No filesystem discovery. Custodian supplies seven pre-pinned, complete game panels."""
    if digest(frozen) != lock or frozen["files"] != sources():
        raise ValueError("Frozen analysis changed")
    if len(pins) != 7 or set(panel) != set(pins) or set(pins) & set(GAMES):
        raise ValueError("Require seven new games")
    seen = set(frozen["signatures"])
    results = {}
    for game, rows in sorted(panel.items()):
        if not isinstance(game, str) or not game.isdecimal() or str(int(game)) != game:
            raise ValueError("Invalid game")
        if not rows or digest(rows) != pins[game]:
            raise ValueError("Panel mismatch")
        sample = []
        for frames in rows:
            x = np.asarray(frames, float)
            sig = digest(x.tolist())
            if (
                sig in seen
                or x.ndim != 3
                or x.shape[1:] != (10, 2)
                or not 8 <= len(x) <= 76
                or not np.isfinite(x).all()
                or (abs(x) > [46, 24.7]).any()
            ):
                raise ValueError("Repeated or unsupported clip")
            seen.add(sig)
            a = observe(dict(x=x, g=game, key=sig, passed=False))
            if "features" in a:
                sample.append(a)
        if len(sample) < 10:
            raise ValueError("Insufficient queue support")
        y = np.array([a["y"] for a in sample])
        x = np.array([a["features"] for a in sample])
        scores = {}
        for name, m in frozen["models"].items():
            p = (m["intercept"] + x[:, : len(m["beta"])] @ m["beta"]).clip(0, 1)
            scores[name] = dict(
                brier=float(np.mean((p - y) ** 2)),
                hits=int(y[np.argsort(-p, kind="stable")[:10]].sum()),
            )
        results[game] = dict(
            n=len(y),
            excluded=len(rows) - len(y),
            events=int(y.sum()),
            early=sum(a["unresolved"] for a in sample),
            scores=scores,
        )
    diff = paired(
        *[
            np.array([r["scores"][name]["brier"] for r in results.values()])
            for name in ("history", "geometry")
        ]
    )
    return dict(
        games=results, delta=diff, meets_rule=bool(diff["wins"] >= 5 and diff["interval"][1] < 0)
    )


if __name__ == "__main__":
    obj = freeze(load())
    with (WORK / "frozen.json").open("x") as f:
        json.dump(obj, f, allow_nan=False)
    print(digest(obj))
