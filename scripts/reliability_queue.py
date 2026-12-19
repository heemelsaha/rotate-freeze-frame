"""RS1 exploratory tie-breaking with a fixed original flag count."""

import argparse
import json
from pathlib import Path

import numpy as np
import reliability_study as rs

REPORT = rs.ROOT / "artifacts/validation/rs1-queue.json"


def result(sample):
    out = {}
    for g in rs.GAMES:
        rows = sorted((r for r in sample if r["g"] == g), key=lambda r: r["key"])
        flag = np.array([r["hard"] for r in rows])
        rank, repeat = [
            np.lexsort((-np.array([r[k] for r in rows]), -flag)) for k in ("score", "repeat")
        ]
        out[g] = {}
        for k in rs.BUDGETS:
            ids = rank[:k]
            out[g][str(k)] = dict(
                original=int(flag[ids].sum()),
                overlap=len(set(ids) & set(repeat[:k])),
                **{f: round(sum(rows[i][f]["rate"] for i in ids), 8) for f in rs.FAMILIES},
            )
    return out


def summary(d):
    return {
        k: {
            name: round(sum(v[k][name] for v in d.values()), 6)
            for name in ("original", "overlap", *rs.FAMILIES)
        }
        for k in map(str, rs.BUDGETS)
    }


def verify(d):
    ref = rs.check()
    if set(d) != set(rs.GAMES):
        raise ValueError("Game mismatch")
    for g in rs.GAMES:
        for k in map(str, rs.BUDGETS):
            r = d[g][k]
            if r["original"] != ref["games"][g]["audit"]["budgets"][k]["original"]["hard"]:
                raise ValueError("Changed original yield")
            if any(not 0 <= x <= int(k) for x in r.values()):
                raise ValueError("Invalid yield")


def prioritize(records):
    """Keep original flags ahead of other clips. Return unsupported clips separately."""
    if len({r["id"] for r in records}) != len(records):
        raise ValueError("Need distinct clip IDs")
    supported = []
    omitted = []
    for r in records:
        if r["state"] in ("no_early_opening", "insufficient_history"):
            omitted.append(r)
        elif r["state"] == "retrospective" and "loss_frame" in r and 0 <= r["support"] <= 1:
            supported.append(r)
        else:
            raise ValueError("Expected retrospective measurements")
    return dict(
        queue=sorted(supported, key=lambda r: (r["loss_frame"] is None, -r["support"])),
        unsupported=omitted,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path)
    parser.add_argument("--rank", type=Path)
    args = parser.parse_args()
    if args.rank is not None:
        if args.data:
            parser.error("Select either --rank or --data")
        print(json.dumps(prioritize(json.loads(args.rank.read_text())), indent=2))
        raise SystemExit
    d = json.loads(REPORT.read_text())
    verify(d)
    if args.data and result(rs.collect(args.data)[1]) != d:
        raise ValueError("Queue did not reproduce")
    print(json.dumps(summary(d), indent=2))
