"""Application-only fit for new clips. Never used to compute OR2 fold errors."""

import argparse
import json
from pathlib import Path

import numpy as np
from pass_study import fit
from selective_study import check
from wait_study import GAMES, ROOT, extract

from rotate.screens.outlet import snapshot
from rotate.screens.resilience import timeline
from rotate.screens.stability import prefix_features

TARGET = ROOT / "src/rotate/screens/interruption.json"


def application(root):
    data = []
    for g in GAMES:
        for r in extract(root, g):
            if not r["ws"]:
                continue
            s = snapshot(r["ws"], r["e"])["start"]
            if s + 5 >= len(r["x"]):
                continue
            features = prefix_features(r["x"][: s + 6], s + 5)
            if not features:
                continue
            v = timeline(r["ws"], s, len(r["x"]))
            data.append((g, features["current"] + features["history"], int(0 in v["counts"][6:])))
    x = np.asarray([r[1] for r in data])
    y = np.asarray([r[2] for r in data])
    group = np.array([r[0] for r in data])
    expected = check()["next_event"]
    if len(y) != expected["n"] or y.sum() != expected["events"]:
        raise ValueError("Incorrect forecast sample")
    result = {}
    for k, n in (("geometry", 3), ("history", 7)):
        values = x[:, :n]
        for g in [*GAMES, None]:
            train = group != g
            sd = values[train].std(0)
            sd = np.where(sd > 1e-9, sd, 1.0)
            mu = values[train].mean(0)
            b = fit((values[train] - mu) / sd, y[train], 10)
            slopes = b[1:] / sd
            intercept = b[0] - mu @ slopes
            if g is None:
                result[k] = np.round([intercept, *slopes], 12).tolist()
            else:
                p = (intercept + values[~train] @ slopes).clip(0, 1)
                mse = np.mean((p - y[~train]) ** 2)
                if abs(mse - expected["folds"][k][g]["error"]) > 1e-7:
                    raise ValueError("Prefix replay failed")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    args = parser.parse_args()
    if application(args.data) != json.loads(TARGET.read_text()):
        raise ValueError("Application fit changed")
    print("Verified 14 prefix-only fold errors and both application fits")
