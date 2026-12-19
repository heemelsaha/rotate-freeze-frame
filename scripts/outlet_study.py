"""LO1. Rebuild only from the seven pinned development games or verify the saved output."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from statistics import mean

import numpy as np
import race_model as m
from pass_study import design, fit, standardize
from wait_study import GAMES, ROOT, extract, noise

from rotate.screens.outlet import LABELS, snapshot, stress, trace
from rotate.screens.unthrown import estimate, mask, paths

REPORT = ROOT / "artifacts/validation/lo1.json"
INPUTS = [
    "docs/experiment_contracts/LO1.md",
    "scripts/outlet_study.py",
    "src/rotate/screens/outlet.py",
    "scripts/race_model.py",
    "scripts/wait_study.py",
    "scripts/pass_study.py",
    "scripts/chain_study.py",
    "src/rotate/screens/unthrown.py",
    "src/rotate/screens/chains.py",
    "artifacts/manifests/aw1-inputs.json",
]
MODELS = {"gap": 1, "geometry": 5, "count": 6, "reserve": 7}


def sensitivity(r, first, actual, rng, mc):
    if first["start"] > 10:
        return
    mc["eligible"] += 1
    sims = noise(r["x"][:26], r["err"], 50, 1, rng)
    if sims is None:
        mc["unsupported"] += 1
        return
    tag = "positive" if actual == "lost" else "negative"
    mc[tag] += 1
    e = estimate(sims)
    for i, signals in enumerate(mask(e)):
        ws, _ = paths(signals)
        if not ws or ws[0]["start"] > 10:
            mc[tag + "_ineligible"] += 1
            continue
        obs = snapshot(ws, {k: v[i] for k, v in e.items()})
        if trace(ws, obs, len(sims[i]))["state"] == "lost":
            mc[tag + "_flag"] += 1


def context(root, g):
    # WT1 reads and verifies the complete game files before yielding any rows.
    events = json.loads((root / g / f"{g}_dynamic_events.json").read_text())
    chances = {c["id"]: c for c in events["chances"]}
    out = {}
    for p in sorted(events["picks"], key=lambda a: a["frame"]):
        cid = p["chanceId"]
        c = chances[cid]
        key = hashlib.sha256(f"WT1/{g}/{cid}".encode()).hexdigest()
        out.setdefault(
            key,
            dict(
                g=g,
                bhr=p["bhrDefType"],
                scr=p["scrDefType"],
                ctx=dict(
                    off=str(c["offTeamId"]),
                    opp=str(c["defTeamId"]),
                    period=str(p["period"]),
                    shot=p["shotClock"],
                    clock=p["gameClock"],
                    start=c["startType"],
                    score=abs(c["homeStartScore"] - c["awayStartScore"]),
                ),
            ),
        )
    return out


def association(rows):
    # Post hoc descriptive analysis only. Refits controls after every omission.
    full = [r for r in rows if r["y"] < 2 and r["views"][15]["at_horizon"] is not None]

    def estimate(group, penalty):
        take = np.ones(len(group), bool)
        x = design(group, take, adjust=True)
        extra = standardize(np.array([r["x"] + [r["elapsed"]] for r in group], float), take)
        label = np.array([int(r["y"] == 0) for r in group])
        y = np.array([r["points"] for r in group])
        return float(fit(np.column_stack((x, extra, label)), y, penalty, free_last=True)[-1])

    return dict(
        n=len(full),
        sensitivity={str(k): estimate(full, k) for k in [1, 10, 100]},
        omit={g: estimate([r for r in full if r["game"] != g], 10) for g in GAMES},
    )


def collect(root):
    rows = []
    mc = Counter()
    flags = Counter()
    for g in GAMES:
        rng = np.random.default_rng(int(g) + 20261219)
        ctx = None
        for r in extract(root, g):
            if ctx is None:
                ctx = context(root, g)
            if not r["ws"]:
                continue
            first = snapshot(r["ws"], r["e"])
            views = {h: trace(r["ws"], first, len(r["x"]), h) for h in (10, 15, 20)}
            state = views[15]["state"]
            sensitivity(r, first, state, rng, mc)
            if state == "lost":
                detail = stress(r["x"])
                if detail["state"] != state:
                    raise ValueError("API mismatch")
                flags["consistent" if detail["consistent"] else "changed"] += 1
                for k in {v for f in detail["failed_checks"] for v in f["checks"]}:
                    flags[k] += 1
            rows.append(
                dict(
                    **ctx[r["key"]],
                    elapsed=(views[15]["expiry"] or first["start"]) - first["start"],
                    game=g,
                    x=first["features"],
                    y=LABELS.index(state),
                    coverage=r["coverage"],
                    views=views,
                    points=r["points"],
                    shot=r["shot"],
                )
            )
    return rows, dict(mc), dict(flags)


def point_loss(x, y, test, points):
    if not x.shape[1]:
        return float(np.mean((points - y.mean()) ** 2))
    scale = x.std(0)
    scale[scale < 1e-9] = 1
    z = (x - x.mean(0)) / scale
    slope = np.linalg.solve(z.T @ z + 10 * np.eye(z.shape[1]), z.T @ (y - y.mean()))
    return float(np.mean((points - y.mean() - (test - x.mean(0)) / scale @ slope) ** 2))


def fold(rows, game):
    x = np.asarray([r["x"] for r in rows], float)
    y = np.asarray([r["y"] for r in rows])
    points = np.array([r["points"] for r in rows], float)
    test = np.array([r["game"] == game for r in rows])
    out = {}
    for name, k in MODELS.items():
        p = m.ridge(x[~test, :k], y[~test], x[test, :k])
        top = np.argsort(-p[:, 0], kind="stable")[:10]
        out[name] = dict(
            **m.loss(p, y[test]),
            hits=int((y[test][top] == 0).sum()),
            expected=float(p[:, 0].sum()),
            actual=int((y[test] == 0).sum()),
        )
    out["mse"] = {
        name: point_loss(x[~test, :k], points[~test], x[test, :k], points[test])
        for name, k in [("average", 0), ("geometry", 5), ("reserve", 7)]
    }
    return out


def tally(rows, h=15):
    dist = Counter(r["views"][h]["state"] for r in rows)
    out = {k: dist[k] for k in LABELS}
    for label in LABELS[:2]:
        cases = [
            r
            for r in rows
            if r["views"][h]["state"] == label and r["views"][h]["at_horizon"] is not None
        ]
        shots = [r["shot"] for r in cases if r["shot"] is not None]
        out[label + "_full"] = dict(
            n=len(cases),
            empty=sum(not r["views"][h]["at_horizon"] for r in cases),
            points=sum(r["points"] for r in cases),
            shots=len(shots),
            quality=round(sum(shots), 6),
        )
    return out


def run(root):
    rows, mc, flags = collect(root)
    games = {g: tally([r for r in rows if r["game"] == g]) for g in GAMES}
    folds = {g: fold(rows, g) for g in GAMES}
    scores = {
        k: {v: mean(f[k][v] for f in folds.values()) for v in ("log", "brier")}
        | {"hits": sum(f[k]["hits"] for f in folds.values())}
        for k in MODELS
    }
    diff = [f["reserve"]["log"] - f["geometry"]["log"] for f in folds.values()]
    omit = [mean(diff[:i] + diff[i + 1 :]) for i in range(len(diff))]
    return dict(
        assumptions=flags,
        adjusted=association(rows),
        games=games,
        folds=folds,
        scores=scores,
        wins=sum(d < 0 for d in diff),
        omission=[min(omit), max(omit)],
        mc=mc,
        points={k: mean(f["mse"][k] for f in folds.values()) for k in folds[GAMES[0]]["mse"]},
        horizons={str(h): tally(rows, h) for h in (10, 15, 20)},
        coverage={
            k: tally([r for r in rows if r["coverage"] == k])
            for k in sorted({r["coverage"] for r in rows})
        },
        backups={str(i): tally([r for r in rows if min(r["x"][5], 1) == i]) for i in (0, 1)},
    )


def rounded(x):
    if isinstance(x, dict):
        return {k: rounded(v) for k, v in x.items()}
    if isinstance(x, list):
        return list(map(rounded, x))
    return round(x, 8) if isinstance(x, float) else x


MAN = ROOT / "artifacts/manifests/lo1.json"


def fingerprints():
    return {
        k: hashlib.sha256((ROOT / k).read_bytes()).hexdigest()
        for k in [*INPUTS, "artifacts/validation/lo1.json", "artifacts/manifests/br1.json"]
    }


def verify(data):
    for h, expected in [("10", (107, 505, 52)), ("15", (152, 415, 97)), ("20", (184, 340, 140))]:
        r = data["horizons"][h]
        if (r["lost"] + r["covered"], r["active"], r["stopped"]) != expected:
            raise ValueError("WT1 totals changed")
    primary = data["horizons"]["15"]
    if set(data["folds"]) != set(GAMES) or set(data["games"]) != set(GAMES):
        raise ValueError("Game mismatch")
    for table in ("coverage", "games", "backups"):
        for label in LABELS:
            if sum(a[label] for a in data[table].values()) != primary[label]:
                raise ValueError("Partition changed")
    for k, expected_total in [("n", 136), ("empty", 73)]:
        if sum(primary[a + "_full"][k] for a in LABELS[:2]) != expected_total:
            raise ValueError("Follow-up changed")
    for g, folds in data["folds"].items():
        for model in MODELS:
            f = folds[model]
            if f["actual"] != data["games"][g]["lost"] or not 0 <= f["hits"] <= min(
                f["actual"], 10
            ):
                raise ValueError("Fold error")
    for model in MODELS:
        for metric in ("log", "brier"):
            if (
                abs(
                    mean(f[model][metric] for f in data["folds"].values())
                    - data["scores"][model][metric]
                )
                > 1e-7
            ):
                raise ValueError("Score mismatch")


def check():
    from race_study import check as parent

    parent()
    if fingerprints() != json.loads(MAN.read_text())["sha256"]:
        raise ValueError("LO1 file drift")
    data = json.loads(REPORT.read_text())
    verify(data)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path)
    args = parser.parse_args()
    saved = check()
    if args.data is not None and rounded(run(args.data)) != saved:
        raise ValueError("LO1 did not reproduce")
    print(json.dumps(saved["scores"], indent=2))
