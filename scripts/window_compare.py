"""Test the extra information from simulated prefixes on common support."""

import json

import numpy as np
from pass_study import fit, standardize
from window_data import GAMES, WORK, load, save
from window_sweep import evaluate, observe


def main():
    draws = json.loads((WORK / "draws.json").read_text())
    rows = []
    extra = []
    for r in load():
        if r["key"] not in draws:
            continue
        a = observe(r)
        d = draws[r["key"]]
        if len(d["any"]) != a["start"] + 6 - 7:
            raise ValueError("Misaligned scenario features")
        rows.append(a)
        extra.append(
            [d["none"][-1], max(d["receiver"][-1]), sum(d["receiver"][-1]), np.mean(d["none"][-6:])]
        )
    if len(rows) != len(draws):
        raise ValueError("Unknown input")
    y = np.array([r["y"] for r in rows])
    x = np.column_stack(([r["features"] for r in rows], extra))
    g = np.array([r["g"] for r in rows])
    p = np.zeros(len(rows))
    for game in GAMES:
        train = g != game
        z = standardize(x, train)
        b = fit(z[train], y[train], 10)
        p[~train] = (b[0] + z[~train] @ b[1:]).clip(0, 1)
    results = evaluate(rows, dict(scenarios=p))
    print({k: v["brier"] for k, v in results.items()})
    save("common", results)


if __name__ == "__main__":
    main()
