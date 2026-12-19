"""Local seven-game adapter. Never scans for other games."""

import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np
from wait_study import GAMES, ROOT, extract

WORK = ROOT / "artifacts/local/window-lab"
DATA = WORK / "development.npz"


def build(root):
    os.umask(0o077)
    WORK.mkdir(parents=True, exist_ok=True)
    data = {}
    index = []
    for g in GAMES:
        for r in extract(root, g):
            k = r["key"]
            data[k] = r["x"]
            data[k + "err"] = r["err"]
            index.append([g, k, r["passed"], r["target"], r["points"], r["shot"]])
        print(g, len(index), flush=True)
    if len(index) != 692 or len(data) != 1384:
        raise ValueError("Unexpected population")
    np.savez(DATA, index=json.dumps(index), **data)
    (WORK / "development.sha256").write_text(hashlib.sha256(DATA.read_bytes()).hexdigest())


def load():
    if hashlib.sha256(DATA.read_bytes()).hexdigest() != (WORK / "development.sha256").read_text():
        raise ValueError("Local data changed")
    with np.load(DATA, allow_pickle=False) as z:
        rows = [
            dict(g=g, key=k, x=z[k], err=z[k + "err"], passed=p, target=t, points=y, shot=q)
            for g, k, p, t, y, q in json.loads(str(z["index"]))
        ]
    if len(rows) != 692 or {r["g"] for r in rows} != set(GAMES):
        raise ValueError("Development games only")
    return rows


def save(name, obj):
    (WORK / (name + ".json")).write_text(
        json.dumps(obj, allow_nan=False, indent=2, default=lambda v: v.tolist()) + "\n"
    )


def data_root():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True, help="Directory of seven pinned games")
    return parser.parse_args().data


if __name__ == "__main__":
    build(data_root())
