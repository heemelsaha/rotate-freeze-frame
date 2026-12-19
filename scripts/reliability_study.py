"""RS1. Disjoint perturbation seeds, fixed review budgets and game-separated forecasts."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

import numpy as np
import outlet_study as lo
import race_model as m
from pass_study import design, fit, standardize
from wait_study import GAMES, ROOT, extract

from rotate.screens.chains import OPTIONS
from rotate.screens.outlet import LABELS, snapshot, trace
from rotate.screens.reliability import events, measure, prefix

REPORT = ROOT / "artifacts/validation/rs1.json"
MAN = ROOT / "artifacts/manifests/rs1.json"
BUDGETS = (5, 10, 20)
FAMILIES = ("offset", "drift")


def outcome_index(root, g):
    events = json.loads((root / g / f"{g}_dynamic_events.json").read_text())
    by = defaultdict(lambda: defaultdict(list))
    for name in ("shots", "turnovers", "free_throws"):
        for r in events[name]:
            by[r["chanceId"]][name].append(r)
    out = {}
    for p in sorted(events["picks"], key=lambda a: a["frame"]):
        cid = p["chanceId"]
        d = by[cid]
        shots = sorted(
            (v for v in d["shots"] if v["startFrame"] > p["frame"]), key=lambda v: v["startFrame"]
        )
        key = hashlib.sha256(f"WT1/{g}/{cid}".encode()).hexdigest()
        out.setdefault(
            key,
            dict(
                shot=int(bool(shots)),
                three=int(bool(shots and shots[0]["three"])),
                turnover=int(any(v["frame"] > p["frame"] for v in d["turnovers"])),
                free_throw=int(any(v["frame"] > p["frame"] for v in d["free_throws"])),
            ),
        )
    return out


def collect(root):
    rows = []
    sample = []
    counts = defaultdict(Counter)
    for g in GAMES:
        ctx = None
        for r in extract(root, g):
            if ctx is None:
                ctx = lo.context(root, g)
                outcomes = outcome_index(root, g)
            if not r["ws"]:
                continue
            a = snapshot(r["ws"], r["e"])
            v = trace(r["ws"], a, len(r["x"]))
            key = r["key"]
            rows.append(
                dict(
                    **ctx[key], y=LABELS.index(v["state"]), x=prefix(r["e"], a), points=r["points"]
                )
            )
            if v["expiry"] is not None and v["at_horizon"] is not None:
                c = counts[v["state"]]
                c.update(outcomes[key])
                c.update(
                    n=1,
                    points=r["points"],
                    quality_sum=r["shot"] or 0,
                    known=int(r["shot"] is not None),
                )
            if a["start"] > 10:
                continue
            x = r["x"][:26]
            s, j, t = events(x[None])
            if (s[0], OPTIONS[j[0]], t[0] >= 0) != (a["start"], a["role"], v["state"] == "lost"):
                raise ValueError("Vectorized event mismatch")
            valid = np.isfinite(r["err"]) & (r["err"] >= 0)
            if not valid.any(0).all():
                continue
            radii = np.nanmedian(np.where(valid, r["err"], np.nan), axis=0)
            seed = int(key[:16], 16) * 3
            score, repeat, assessment = [
                measure(x, radii, num, seed + i, int(j[0])) for i, num in enumerate((64, 64, 100))
            ]
            sample.append(
                dict(
                    g=g,
                    key=key,
                    hard=int(t[0] >= 0),
                    score=score["support"],
                    repeat=repeat["support"],
                    **assessment,
                )
            )
    return rows, sample, {k: dict(v) for k, v in counts.items()}


def tied(values, target, k):
    cut = np.sort(values)[-k]
    above = values > cut
    return float(target[above].sum() + (k - above.sum()) * target[values == cut].mean())


def audit(sample, g):
    rows = sorted((r for r in sample if r["g"] == g), key=lambda r: r["key"])
    prevalence = mean(r["hard"] for r in sample if r["g"] != g)
    flag, score, repeat = [
        np.array([r[k] for r in rows], float) for k in ("hard", "score", "repeat")
    ]
    predictions = dict(
        hard=flag,
        prevalence=np.full(len(rows), prevalence),
        shrink=(flag + prevalence) / 2,
        support=score,
    )
    loss = {}
    for family in FAMILIES:
        p = np.array([r[family]["rate"] for r in rows])
        loss[family] = {
            k: float((p * (1 - q) ** 2 + (1 - p) * q**2).mean()) for k, q in predictions.items()
        }
    budgets = {}
    for k in BUDGETS:
        if len(rows) < k:
            raise ValueError("Too few eligible clips")
        a, b, c = [np.argsort(-v, kind="stable")[:k] for v in (flag, score, repeat)]
        table = {"overlap": len(set(b) & set(c))}
        for name, target in [("original", flag)] + [
            (f, np.array([r[f]["rate"] for r in rows])) for f in FAMILIES
        ]:
            table[name] = dict(
                hard=float(target[a].sum()),
                tie=tied(flag, target, k),
                support=float(target[b].sum()),
            )
        budgets[str(k)] = table
    return dict(n=len(rows), positives=int(flag.sum()), loss=loss, budgets=budgets)


def forecast(rows, g):
    test = np.array([r["g"] == g for r in rows])
    train = ~test
    y = np.array([r["y"] for r in rows])
    pts = np.array([r["points"] for r in rows], float)
    x = np.array([r["x"] for r in rows], float)
    controls = design(rows, train)
    pred = {}
    errors = {"mean": float(((pts[test] - pts[train].mean()) ** 2).mean())}
    for name, n in (("context", 0), ("count", 6), ("expanded", 9)):
        z = np.column_stack([controls, standardize(x[:, :n], train)])
        beta = fit(z[train], pts[train])
        errors[name] = float(((pts[test] - beta[0] - z[test] @ beta[1:]) ** 2).mean())
        if n:
            p = m.ridge(x[train, :n], y[train], x[test, :n])
            rank = np.argsort(-p[:, 0], kind="stable")
            pred[name] = dict(
                **m.loss(p, y[test]),
                hits={str(k): int((y[test][rank[:k]] == 0).sum()) for k in BUDGETS},
            )
    return dict(points=errors, **pred)


def run(root):
    rows, sample, counts = collect(root)
    x = np.array([r["x"] for r in rows], float)
    y = np.array([r["y"] for r in rows])
    frozen = {
        name: {k: v.tolist() for k, v in m.coefficients(x[:, :n], y).items()}
        for name, n in [("count", 6), ("expanded", 9)]
    }
    if len(rows) != 664 or len(sample) != 507:
        raise ValueError("Population changed")
    games = {g: dict(audit=audit(sample, g), prediction=forecast(rows, g)) for g in GAMES}
    repeats = {
        f: {
            str(y): {
                k: mean(r[f][k] for r in sample if r["hard"] == y)
                for k in ("rate", "same", "unavailable")
            }
            for y in (0, 1)
        }
        for f in FAMILIES
    }
    return lo.rounded(dict(games=games, repeats=repeats, outcomes=counts, frozen=frozen))


def summarize(d):
    games = list(d["games"].values())
    audits = [r["audit"] for r in games]
    forecasts = [r["prediction"] for r in games]
    scores = {}
    wins = {}
    for f in FAMILIES:
        scores[f] = {
            k: mean(a["loss"][f][k] for a in audits)
            for k in ("hard", "prevalence", "shrink", "support")
        }
        wins[f] = sum(a["loss"][f]["support"] < a["loss"][f]["hard"] for a in audits)
    budget = {}
    for k in map(str, BUDGETS):
        entries = [a["budgets"][k] for a in audits]
        budget[k] = {
            f: {name: sum(a[f][name] for a in entries) for name in ("hard", "tie", "support")}
            for f in ("original", *FAMILIES)
        }
        budget[k]["overlap"] = sum(a["overlap"] for a in entries)
    event = {}
    for name in ("count", "expanded"):
        event[name] = {k: mean(p[name][k] for p in forecasts) for k in ("log", "brier")}
        event[name]["hits"] = [sum(p[name]["hits"][str(k)] for p in forecasts) for k in BUDGETS]
    return lo.rounded(
        dict(
            loss=scores,
            wins=wins,
            budget=budget,
            event=event,
            forecast_wins=sum(p["expanded"]["log"] < p["count"]["log"] for p in forecasts),
            points={k: mean(p["points"][k] for p in forecasts) for k in forecasts[0]["points"]},
        )
    )


def verify(d):
    reference = lo.check()
    if set(d["games"]) != set(GAMES):
        raise ValueError("Changed games")
    for key, total in (("n", 507), ("positives", 69)):
        if sum(g["audit"][key] for g in d["games"].values()) != total:
            raise ValueError("Changed early population")
    for game, v in d["games"].items():
        f = v["prediction"]["count"]
        ref = reference["folds"][game]["count"]
        if any(f[k] != ref[k] for k in ("log", "brier", "n")) or f["hits"]["10"] != ref["hits"]:
            raise ValueError("Forecast baseline drift")
        for k, r in v["audit"]["budgets"].items():
            if not 0 <= r["overlap"] <= int(k) or any(
                not 0 <= v <= int(k) + 1e-7 for f in ("original", *FAMILIES) for v in r[f].values()
            ):
                raise ValueError("Impossible ranking")
    for name, r in d["outcomes"].items():
        raw = reference["horizons"]["15"][name + "_full"]
        if (r["points"], r["n"], r["known"]) != (raw["points"], raw["n"], raw["shots"]):
            raise ValueError("Outcome mismatch")


def fingerprints():
    names = [
        "scripts/reliability_study.py",
        "src/rotate/screens/reliability.py",
        "docs/experiment_contracts/RS1.md",
        "artifacts/validation/rs1.json",
        "src/rotate/screens/rs1.json",
        "artifacts/manifests/lo1.json",
    ]
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in names}


def check():
    if fingerprints() != json.loads(MAN.read_text())["sha256"]:
        raise ValueError("RS1 drift")
    data = json.loads(REPORT.read_text())
    verify(data)
    if data["frozen"] != json.loads((ROOT / "src/rotate/screens/rs1.json").read_text()):
        raise ValueError("Forecast artifact drift")
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path)
    args = parser.parse_args()
    saved = check()
    if args.data and run(args.data) != saved:
        raise ValueError("RS1 did not reproduce")
    print(json.dumps(summarize(saved), indent=2))
