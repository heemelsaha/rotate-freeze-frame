"""Post hoc comparison of review budgets on LO1, using identical decision frames."""

import argparse
import json
from pathlib import Path

import numpy as np
import outlet_study as study
import race_model as m

REPORT = study.ROOT / "artifacts/validation/outlet-budget.json"
BUDGETS = (5, 10, 20)


def score(rows, game):
    test = np.array([r["game"] == game for r in rows])
    x = np.array([r["x"] for r in rows], float)
    y = np.array([r["y"] for r in rows])
    truth = y[test] == 0
    if len(truth) < max(BUDGETS):
        raise ValueError("Not enough candidates")
    pressure = x[test, 2]
    order = {
        "pressure": np.argsort(pressure, kind="stable"),
        "count_then_pressure": np.lexsort((pressure, x[test, 5])),
    }
    for k in ("geometry", "count", "reserve"):
        a = x[:, : study.MODELS[k]]
        prob = m.ridge(a[~test], y[~test], a[test])
        order[k] = np.argsort(-prob[:, 0], kind="stable")
    return {
        str(b): {k: int(truth[idx[:b]].sum()) for k, idx in order.items()}
        | {"random_expectation": round(float(truth.mean() * b), 8)}
        for b in BUDGETS
    }


def run(root):
    rows = []
    for g in study.GAMES:
        for r in study.extract(root, g):
            if r["ws"]:
                opening = study.snapshot(r["ws"], r["e"])
                status = study.trace(r["ws"], opening, len(r["x"]))["state"]
                rows.append(dict(game=g, x=opening["features"], y=study.LABELS.index(status)))
    games = {g: score(rows, g) for g in study.GAMES}
    return {
        "games": games,
        "totals": {
            str(b): {
                k: round(sum(v[str(b)][k] for v in games.values()), 7)
                for k in games[study.GAMES[0]][str(b)]
            }
            for b in BUDGETS
        },
    }


def verify(d):
    base = study.check()
    if set(d["games"]) != set(study.GAMES):
        raise ValueError("Missing games")
    for g, group in d["games"].items():
        for k in ["geometry", "count", "reserve"]:
            if group["10"][k] != base["folds"][g][k]["hits"]:
                raise ValueError("LO1 benchmark mismatch")
        for k in group["10"]:
            last = 0
            for b in BUDGETS:
                hits = group[str(b)][k]
                if not last <= hits <= min(b, base["games"][g]["lost"]):
                    raise ValueError("Invalid yield")
                last = hits
    for b, table in d["totals"].items():
        for k, n in table.items():
            if n != round(sum(v[b][k] for v in d["games"].values()), 7):
                raise ValueError("Budget sum mismatch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path)
    args = parser.parse_args()
    saved = json.loads(REPORT.read_text())
    verify(saved)
    if args.data and run(args.data) != saved:
        raise ValueError("Budget results changed")
    print(json.dumps(saved["totals"], indent=2))
