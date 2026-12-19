"""OR1. Offline aggregate replay, with whole-game tests of availability history."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from statistics import mean

import numpy as np
import outlet_study as lo
import reliability_study as rs
from pass_study import design, fit, noise, standardize
from wait_study import GAMES, ROOT, extract

from rotate.screens.outlet import snapshot, trace
from rotate.screens.resilience import movement, recovery, timeline
from rotate.screens.unthrown import estimate, mask

REPORT = ROOT / "artifacts/validation/or1.json"
MAN = ROOT / "artifacts/manifests/or1.json"
DURATIONS = (10, 15, 20)
RETURNS = (5, 10, 15)


def interruptions(ok, start):
    # Confirmations begin at absolute frame 7. Once open, keep the state until
    # three consecutive failures. The final sample contributes no extra time.
    live = np.zeros((len(ok), 4), bool)
    empty = []
    for i in range(start + 15 - 6):
        three = ok[:, i : i + 3]
        live = (live | three.all(1)) & three.any(1)
        if i + 7 >= start:
            empty.append(~live.any(1))
    if len(empty) != 16:
        raise ValueError("Incomplete timeline")
    states = np.column_stack(empty)
    return states[:, :-1].sum(1) / 25, states.any(1)


def perturb(r, start, actual):
    result = {}
    if start > 10:
        return result
    for i, (name, rho) in enumerate((("offset", 1), ("drift", 0.98))):
        rng = np.random.default_rng(int(r["key"][:16], 16) + i + 203)
        sims = noise(r["x"][:26], r["err"], 50, rho, rng)
        if sims is None:
            return {}
        seconds, event = interruptions(mask(estimate(sims)), start)
        result[name] = dict(
            mae=float(abs(seconds - actual["empty_seconds"]).mean()),
            flips=float((event != (actual["first_empty"] is not None)).mean()),
        )
    return result


def collect(root):
    rows = []
    for g in GAMES:
        ctx = None
        for r in extract(root, g):
            if ctx is None:
                ctx = lo.context(root, g)
                outcomes = rs.outcome_index(root, g)
            if not r["ws"]:
                continue
            n = len(r["x"])
            ws, e = r["ws"], r["e"]
            first = snapshot(ws, e)
            s = first["start"]
            views = {h: timeline(ws, s, n, h) for h in DURATIONS}
            v = views[15]
            ref = trace(ws, first, n)
            item = dict(
                **ctx[r["key"]],
                **outcomes[r["key"]],
                coverage=r["coverage"],
                views=views,
                pathway=ref["state"],
                points=r["points"],
                quality=r["shot"],
                early=s <= 10,
            )
            if ref["state"] == "lost":
                t = ref["expiry"]
                if t != v["first_empty"]:
                    raise ValueError("Original loss drift")
                item["returns"] = {h: recovery(ws, first["role"], t, n, h) for h in RETURNS}
                item["mechanism"] = movement(r["x"], first["role"], t)
            if v["state"] != "incomplete":
                item["now"] = [
                    v["counts"][-1],
                    *[float(e[k][s + 10].max()) for k in ("gap", "score", "margin")],
                ]
                item["history"] = [
                    v[k] for k in ("empty_seconds", "multiple_seconds", "longest_seconds")
                ] + [int(v["first_empty"] is not None)]
                item["error"] = perturb(r, s, v)
            rows.append(item)
    return rows


def describe(rows, h):
    states = Counter(r["views"][h]["state"] for r in rows)
    full = [r["views"][h] for r in rows if r["views"][h]["state"] != "incomplete"]
    unknown = sum(
        r["views"][h]["state"] == "incomplete" and r["views"][h]["first_empty"] is None
        for r in rows
    )
    return dict(
        n=len(rows),
        complete=len(full),
        unresolved=unknown,
        **{k: states[k] for k in ["continuous", "restored", "empty", "incomplete"]},
        **{
            k: mean(v[k] for v in full) if full else None
            for k in ("empty_seconds", "multiple_seconds", "longest_seconds")
        },
    )


def mse(z, y, train, binary):
    coef = fit(z[train], y[train])
    pred = coef[0] + z[~train] @ coef[1:]
    if binary:
        pred = np.clip(pred, 0, 1)
    return float(((pred - y[~train]) ** 2).mean())


def compare(rows, target):
    group = [r for r in rows if r[target] is not None]
    y = np.array([r[target] for r in group], float)
    game = np.array([r["g"] for r in group])
    current = np.array([r["now"] for r in group])
    past = np.array([r["history"] for r in group])
    binary = target in {"shot", "turnover", "free_throw"}
    folds = {}
    for g in GAMES:
        train = game != g
        ctx = design(group, train)
        base = np.column_stack([ctx, standardize(current, train)])
        hist = np.column_stack([base, standardize(past, train)])
        folds[g] = dict(
            n=int((~train).sum()),
            average=float(((y[~train] - y[train].mean()) ** 2).mean()),
            context=mse(ctx, y, train, binary),
            now=mse(base, y, train, binary),
            history=mse(hist, y, train, binary),
        )
    metrics = {
        k: mean(r[k] for r in folds.values()) for k in ("average", "context", "now", "history")
    }
    delta = np.array([r["history"] - r["now"] for r in folds.values()])
    rng = np.random.default_rng(20261218)
    samples = rng.choice(delta, (10000, len(delta))).mean(1)
    result = dict(
        n=len(group),
        folds=folds,
        metrics=metrics,
        wins=int((delta < 0).sum()),
        diff=float(delta.mean()),
        interval=np.quantile(samples, [0.025, 0.975]).tolist(),
    )
    if target == "points":
        # Within-game permutation leaves each fold's standardization unchanged.
        null = []
        prepared = []
        for g in GAMES:
            train = game != g
            base = np.column_stack([design(group, train), standardize(current, train)])
            prepared.append((train, base, standardize(past, train)))
        for _ in range(199):
            order = np.arange(len(y))
            for g in GAMES:
                order[game == g] = rng.permutation(order[game == g])
            null.append(
                mean(
                    mse(np.column_stack([base, h[order]]), y, tr, False) for tr, base, h in prepared
                )
            )
        result["shuffled_at_least_as_good"] = sum(v <= metrics["history"] for v in null)
        result["shuffled_median"] = float(np.median(null))
        result["advance"] = bool(
            min(metrics[k] for k in ("average", "context", "now")) > metrics["history"]
            and result["wins"] >= 5
            and result["shuffled_at_least_as_good"] < 10
        )
    return result


def run(root):
    rows = collect(root)
    complete = [r for r in rows if "history" in r]
    loss = [r for r in rows if "returns" in r]
    returns = {}
    for h in RETURNS:
        c = Counter(r["returns"][h]["state"] for r in loss)
        observed = [
            r["returns"][h]["seconds"] for r in loss if r["returns"][h]["seconds"] is not None
        ]
        returns[str(h)] = {k: c[k] for k in ("same", "different", "both", "absent", "stopped")}
        returns[str(h)]["median_observed"] = float(np.median(observed)) if observed else None
    mechanisms = Counter()
    for r in loss:
        a = r["mechanism"]
        mechanisms[
            "both"
            if a["attack"] and a["defence"]
            else "attack"
            if a["attack"]
            else "defence"
            if a["defence"]
            else "neither"
        ] += 1
        mechanisms["single" if len(a["single"]) == 1 else "several" if a["single"] else "none"] += 1
    stress = {}
    for k in ("interrupted", "continuous"):
        subset = [
            r for r in complete if r["early"] and bool(r["history"][-1]) == (k == "interrupted")
        ]
        ok = [r for r in subset if r["error"]]
        stress[k] = dict(
            n=len(subset),
            supported=len(ok),
            **{
                name: {
                    metric: mean(r["error"][name][metric] for r in ok)
                    for metric in ("mae", "flips")
                }
                for name in ("offset", "drift")
            },
        )
    return lo.rounded(
        dict(
            horizons={str(h): describe(rows, h) for h in DURATIONS},
            pathways={
                k: describe([r for r in rows if r["pathway"] == k], 15)
                for k in ("lost", "covered", "active", "stopped")
            },
            games={g: describe([r for r in rows if r["g"] == g], 15) for g in GAMES},
            coverage={
                k: describe([r for r in rows if r["coverage"] == k], 15)
                for k in sorted({r["coverage"] for r in rows})
            },
            returns=returns,
            mechanisms=dict(mechanisms),
            stress=stress,
            models={
                target: compare(complete, target)
                for target in ("points", "turnover", "shot", "free_throw", "quality")
            },
        )
    )


def verify(d):
    old = rs.check()
    if set(d["games"]) != set(old["games"]):
        raise ValueError("Changed games")
    for h, n in (("10", 606), ("15", 551), ("20", 492)):
        r = d["horizons"][h]
        if (
            r["complete"] != n
            or r["n"] != 664
            or r["incomplete"] + n != 664
            or sum(r[k] for k in ("continuous", "restored", "empty")) != n
        ):
            raise ValueError("Invalid observation flow")
        if not 0 <= r["unresolved"] <= r["incomplete"]:
            raise ValueError("Invalid bounds")
    for name in ("coverage", "games", "pathways"):
        for key in ("n", "continuous", "restored", "empty", "incomplete"):
            if sum(r[key] for r in d[name].values()) != d["horizons"]["15"][key]:
                raise ValueError("Aggregate drift")
    if d["pathways"]["lost"]["restored"] != 23 or d["horizons"]["15"]["empty"] != 73:
        raise ValueError("LO1 mismatch")
    prev = 0
    for h in RETURNS:
        r = d["returns"][str(h)]
        observed = sum(r[k] for k in ("same", "different", "both"))
        if observed < prev or observed + r["absent"] + r["stopped"] != 101:
            raise ValueError("Invalid return counts")
        prev = observed
    for keys in (("both", "defence", "attack", "neither"), ("single", "several", "none")):
        if sum(d["mechanisms"].get(k, 0) for k in keys) != 101:
            raise ValueError("Invalid attribution check")
    for m in d["models"].values():
        if m["n"] != sum(f["n"] for f in m["folds"].values()) or set(m["folds"]) != set(GAMES):
            raise ValueError("Fold mismatch")
        for k, v in m["metrics"].items():
            if abs(mean(f[k] for f in m["folds"].values()) - v) > 1e-7:
                raise ValueError("Score drift")


def fingerprints():
    keys = [
        "artifacts/validation/or1.json",
        "scripts/resilience_study.py",
        "src/rotate/screens/resilience.py",
        "docs/experiment_contracts/OR1.md",
        "artifacts/manifests/rs1.json",
    ]
    return {k: hashlib.sha256((ROOT / k).read_bytes()).hexdigest() for k in keys}


def check():
    if fingerprints() != json.loads(MAN.read_text())["sha256"]:
        raise ValueError("OR1 drift")
    saved = json.loads(REPORT.read_text())
    verify(saved)
    return saved


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path)
    args = parser.parse_args()
    saved = check()
    if args.data and run(args.data) != saved:
        raise ValueError("OR1 did not reproduce")
    print(json.dumps({k: saved[k] for k in ("horizons", "returns", "mechanisms")}, indent=2))
