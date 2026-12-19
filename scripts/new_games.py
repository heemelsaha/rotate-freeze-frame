"""Prospective external validation. Requires independently prepared, authorized prefixes."""

import argparse
import hashlib
import json
from pathlib import Path
from statistics import mean

from pass_study import GAMES, calibrate, check, extract, fold, interval, positions

from rotate.screens.film import Screen

KNOWN = set(GAMES) | {"178442", "184439", "114234"}


def external(folder, manifest):
    """Verify the declared seven new game identifiers before reading any clips."""
    pins = json.loads(manifest.read_text())
    if (
        not isinstance(pins, dict)
        or len(pins) != 7
        or set(pins) & KNOWN
        or not all(g.isascii() and g.isdecimal() and g == str(int(g)) for g in pins)
    ):
        raise ValueError("Need seven distinct new canonical numeric game IDs")
    seen = set()
    for g, digest in pins.items():
        path = folder / (g + ".json")
        if path.is_symlink():
            raise ValueError("Unexpected link")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("External game mismatch")
        cases = json.loads(raw)
        if not cases:
            raise ValueError("Missing external plays")
        group = []
        for row in cases:
            if row["game"] != g or len(row["frames"]) != 51:
                raise ValueError("Require exact 2 s prefixes")
            clip = Screen.model_validate(dict(id=row["id"], frames=row["frames"]))
            signature = hashlib.sha256(json.dumps(clip.frames, sort_keys=True).encode()).hexdigest()
            if (g, clip.id) in seen or signature in seen:
                raise ValueError("Duplicate prefix")
            seen.update([(g, clip.id), signature])
            ctx = row["context"]
            if (
                set(ctx) != {"off", "opp", "period", "clock", "shot", "start", "score"}
                or type(row["points"]) is not int
                or row["points"] < 0
            ):
                raise ValueError("Invalid external schema")
            group.append(dict(g=g, x=positions(clip.frames), ctx=ctx, y=row["points"]))
        yield g, group


def run(data, folder, manifest):
    check()
    groups = dict(external(folder, manifest))
    train = []
    clocks = {}
    for g in GAMES:
        rows, clocks[g], _ = extract(data, g)
        train.extend(r for r in rows if len(r["x"]) >= 51)
    if len(train) != 320:
        raise ValueError("Reference cohort mismatch")
    held = {g: fold(train + rows, GAMES, *calibrate(clocks, GAMES)) for g, rows in groups.items()}
    delta = [r["mse"]["chains"] - r["mse"]["windows"] for r in held.values()]
    limits = interval(delta)
    return dict(
        folds=held,
        delta=mean(delta),
        interval=limits,
        passes=sum(v < 0 for v in delta) >= 5 and limits[1] < 0,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("data", "folder", "manifest"):
        p.add_argument(key, type=Path)
    args = p.parse_args()
    print(json.dumps(run(args.data, args.folder, args.manifest), allow_nan=False, indent=2))
