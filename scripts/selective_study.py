"""OR2. Evaluate selective calls and nested, game-separated shrinkage."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import outlet_study as lo
import reliability_study as rs
import resilience_study as or1
from pass_study import design, fit, standardize
from wait_study import GAMES, ROOT, extract

from rotate.screens.outlet import snapshot
from rotate.screens.resilience import timeline
from rotate.screens.stability import prefix_features, screen

REPORT = ROOT / "artifacts/validation/or2.json"
MAN = ROOT / "artifacts/manifests/or2.json"
GRID = [(0.0, 1000)] + [(w, p) for w in (0.25, 0.5, 0.75, 1.0) for p in (1000, 100, 10)]


def collect(root):
    rows = []
    for g in GAMES:
        ctx = lo.context(root, g)
        outcomes = rs.outcome_index(root, g)
        for r in extract(root, g):
            if not r["ws"]:
                continue
            e, x = r["e"], r["x"]
            s = snapshot(r["ws"], e)["start"]
            t = s + 15
            if t >= len(x):
                continue
            v = timeline(r["ws"], s, len(x))
            interrupted = v["first_empty"] is not None
            h = x[t, 0]
            gaps = np.sort(np.linalg.norm(x[t, 5:] - h, axis=1))
            item = dict(
                **ctx[r["key"]],
                **outcomes[r["key"]],
                points=r["points"],
                quality=r["shot"],
                current=[
                    v["counts"][-1],
                    *[e[k][t - 5].max() for k in ("gap", "score", "margin")],
                    h[0],
                    abs(h[1]),
                    np.linalg.norm(h - x[t - 5, 0]),
                    *gaps[:2],
                ],
                history=[v[k] for k in ("empty_seconds", "multiple_seconds", "longest_seconds")]
                + [int(interrupted)],
            )
            if s <= 10:
                item["class"] = "interrupted" if interrupted else "continuous"
                gate = screen(
                    x[: t + 1], r["err"][: t + 1], s, interrupted, int(r["key"][:16], 16) + 50213
                )
                item["gate"] = gate["call"]
                item["soft"] = gate.get("simulated_interruption")
                item["test"] = or1.perturb(r, s, v)
            rows.append(item)
    return rows


def summary(rows):
    out = {"n": len(rows)}
    if rows:
        for key in ("offset", "drift"):
            out[key] = {k: np.mean([r["test"][key][k] for r in rows]) for k in ("flips", "mae")}
    return out


def stress(rows):
    result = {}
    for label in ("continuous", "interrupted"):
        group = [r for r in rows if r.get("class") == label]
        eligible = [r for r in group if r["test"]]
        kept = [r for r in eligible if r["gate"] == label]
        result[label] = dict(
            original=summary(eligible),
            soft=soft(group),
            retained=summary(kept),
            review=summary([r for r in eligible if r["gate"] == "review"]),
            unsupported=sum(r["gate"] == "unsupported" for r in group),
            games={
                g: dict(
                    original=summary([r for r in eligible if r["g"] == g]),
                    retained=summary([r for r in kept if r["g"] == g]),
                )
                for g in GAMES
            },
        )
    return result


def predictions(rows, y, train, test, hist, binary):
    if (train & test).any() or {r["g"] for r, u in zip(rows, train, strict=True) if u} & {
        r["g"] for r, u in zip(rows, test, strict=True) if u
    }:
        raise ValueError("Game leakage")
    x = np.array([r["current"] + (r["history"] if hist else []) for r in rows])
    z = np.column_stack([design(rows, train), standardize(x, train)])
    avg = y[train].mean()
    pred = {}
    for p in (1000, 100, 10):
        coef = fit(z[train], y[train], p)
        pred[p] = coef[0] + z[test] @ coef[1:]
    a = np.array([avg + w * (pred[p] - avg) for w, p in GRID])
    return a.clip(0, 1) if binary else a


def choose(errors):
    best = errors.mean(0).argmin()
    delta = errors - errors[:, best, None]
    return int(np.flatnonzero(delta.mean(0) <= delta.std(0, ddof=1) / np.sqrt(len(errors)))[0])


def folds(rows, target, hist):
    y = np.array([r[target] for r in rows], float)
    groups = np.array([r["g"] for r in rows])
    binary = target in ("turnover", "shot", "free_throw")

    def losses(fit_mask, test_mask):
        pred = predictions(rows, y, fit_mask, test_mask, hist, binary)
        return ((pred - y[test_mask]) ** 2).mean(1)

    out = {}
    for g in GAMES:
        train = groups != g
        index = choose(
            np.array([losses(train & (groups != k), groups == k) for k in GAMES if k != g])
        )
        errors = losses(train, ~train)
        w, p = GRID[index]
        out[g] = dict(weight=w, penalty=p if w else None, error=errors[index], average=errors[0])
    return out


def paired(a, b):
    d = a - b
    boot = np.random.default_rng(20419).choice(d, (10000, len(d))).mean(1)
    return dict(
        delta=d.mean(),
        wins=int((d < -1e-12).sum()),
        interval=np.quantile(boot, [0.025, 0.975]).tolist(),
    )


def compare(rows, target):
    group = [r for r in rows if r[target] is not None]
    base = folds(group, target, False)
    hist = folds(group, target, True)
    a, b, c = [
        np.array([model[g][k] for g in GAMES])
        for model, k in ((base, "average"), (base, "error"), (hist, "error"))
    ]
    tests = dict(mean=paired(c, a), current=paired(c, b))
    return dict(
        n=len(group),
        average=a.mean(),
        current=b.mean(),
        history=c.mean(),
        tests=tests,
        folds=dict(current=base, history=hist),
        passes=all(v["wins"] >= 5 and v["interval"][1] < 0 for v in tests.values()),
    )


def rounded(d):
    if isinstance(d, dict):
        return {k: rounded(v) for k, v in d.items()}
    if isinstance(d, list):
        return [rounded(v) for v in d]
    return round(float(d), 8) if isinstance(d, float) else d


def next_event(root):
    rows = []
    stops = 0
    for g in GAMES:
        for r in extract(root, g):
            if not r["ws"]:
                continue
            s = snapshot(r["ws"], r["e"])["start"]
            t = s + 5
            if len(r["x"]) <= t:
                continue
            data = prefix_features(r["x"], t)
            if not data:
                continue
            v = timeline(r["ws"], s, len(r["x"]))
            event = 0 in v["counts"][6:]
            stops += int(not event and v["state"] == "incomplete")
            rows.append(
                (
                    g,
                    event,
                    data["current"] + data["history"],
                    not event and v["state"] == "incomplete",
                )
            )
    return dict(
        **event_scores(rows), stops=stops, resolved=event_scores([r for r in rows if not r[3]])
    )


def event_scores(rows):
    x = np.asarray([r[2] for r in rows])
    y = np.asarray([r[1] for r in rows], float)
    groups = np.array([r[0] for r in rows])
    out = {}
    for k, cols in {
        "average": [],
        "count": [0],
        "geometry": [0, 1, 2],
        "history": list(range(7)),
        "run": [0, 1, 2, 4],
        "without_run": [0, 1, 2, 3, 5, 6],
    }.items():
        out[k] = {}
        for g in GAMES:
            train = groups != g
            z = standardize(x[:, cols], train)
            b = fit(z[train], y[train], 10)
            p = (b[0] + z[~train] @ b[1:]).clip(0, 1)
            out[k][g] = dict(
                n=len(p),
                events=int(y[~train].sum()),
                error=np.mean((p - y[~train]) ** 2),
                hits=int(y[~train][np.argsort(-p, kind="stable")[:10]].sum()),
            )
    errors = {k: np.array([v[g]["error"] for g in GAMES]) for k, v in out.items()}
    return dict(
        n=len(rows),
        events=int(y.sum()),
        folds=out,
        metrics={
            k: dict(error=e.mean(), hits=sum(v["hits"] for v in out[k].values()))
            for k, e in errors.items()
        },
        tests={k: paired(errors["history"], e) for k, e in errors.items() if k != "history"},
    )


def soft(group):
    cases = [r for r in group if r["test"] and r["gate"] != "unsupported"]
    out = {}
    for k in ("offset", "drift"):
        flips = np.array([r["test"][k]["flips"] for r in cases])
        p = np.array([r["soft"][k] for r in cases])
        q = 1 - p if cases[0]["class"] == "interrupted" else p
        out[k] = dict(
            n=len(cases), hard=flips.mean(), soft=np.mean(flips * (1 - q) ** 2 + (1 - flips) * q**2)
        )
    return out


def run(root):
    rows = collect(root)
    return rounded(
        dict(
            next_event=next_event(root),
            stress=stress(rows),
            models={k: compare(rows, k) for k in or1.check()["models"]},
        )
    )


def verify(d):
    original = or1.check()
    event = d["next_event"]
    if (
        event["n"] - event["stops"] != event["resolved"]["n"]
        or event["events"] != event["resolved"]["events"]
    ):
        raise ValueError("Censoring mismatch")
    for subset in (event, event["resolved"]):
        for model, fold in subset["folds"].items():
            if set(fold) != set(GAMES) or any(
                sum(r[k] for r in fold.values()) != subset[k] for k in ("n", "events")
            ):
                raise ValueError("Invalid forecast population")
            if (
                abs(
                    np.mean([r["error"] for r in fold.values()]) - subset["metrics"][model]["error"]
                )
                > 1e-7
            ):
                raise ValueError("Invalid Brier score")
    if set(d["models"]) != set(original["models"]) or set(d["stress"]) != set(original["stress"]):
        raise ValueError("Missing comparisons")
    for key, v in d["stress"].items():
        old = original["stress"][key]
        if (
            v["original"]["n"] != old["supported"]
            or v["retained"]["n"] + v["review"]["n"] + v["unsupported"] != old["n"]
        ):
            raise ValueError("Support changed")
        for family in ("offset", "drift"):
            if v["original"][family] != old[family]:
                raise ValueError("Noise replay changed")
        for pop in ("retained", "original"):
            if (
                set(v["games"]) != set(GAMES)
                or sum(r[pop]["n"] for r in v["games"].values()) != v[pop]["n"]
            ):
                raise ValueError("Game support changed")
    for key, v in d["models"].items():
        old = original["models"][key]
        if v["n"] != old["n"] or v["average"] != old["metrics"]["average"]:
            raise ValueError("Target or baseline drift")
        for model, fold in v["folds"].items():
            if (
                set(fold) != set(GAMES)
                or abs(np.mean([f["error"] for f in fold.values()]) - v[model]) > 1e-7
            ):
                raise ValueError("Game scores inconsistent")
            for g, f in fold.items():
                if (
                    f["average"] != old["folds"][g]["average"]
                    or (f["weight"], f["penalty"] or 1000) not in GRID
                ):
                    raise ValueError("Training average or weight changed")


def fingerprints():
    return {
        k: hashlib.sha256((ROOT / k).read_bytes()).hexdigest()
        for k in (
            "scripts/selective_study.py",
            "src/rotate/screens/stability.py",
            "docs/experiment_contracts/OR2.md",
            "artifacts/validation/or2.json",
            "artifacts/manifests/or1.json",
        )
    }


def check():
    if fingerprints() != json.loads(MAN.read_text())["sha256"]:
        raise ValueError("OR2 drift")
    d = json.loads(REPORT.read_text())
    verify(d)
    return d


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path)
    args = parser.parse_args()
    saved = check()
    if args.data and run(args.data) != saved:
        raise ValueError("Did not reproduce OR2")
    print("OR2 verified")
