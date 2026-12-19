"""Apply two frozen RS1 forecasts to a newly authorized, predeclared seven-game cohort."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from statistics import mean

import numpy as np
from new_games import KNOWN
from race_model import loss
from reliability_study import check

from rotate.screens.film import Screen
from rotate.screens.outlet import LABELS, diagnose
from rotate.screens.reliability import forecast
from rotate.screens.unthrown import positions


def evaluate(clips):
    flow = Counter()
    ys = []
    scores = {"count": [], "expanded": []}
    for clip in clips:
        flow["submitted"] += 1
        stop = min([76, len(clip.frames), *(clip.pass_frames or [])])
        if stop < 8:
            flow["too_short"] += 1
            continue
        row = diagnose(positions(clip.frames[:stop]), 15, 53, 0.8)
        flow[row["state"]] += 1
        if row["state"] not in LABELS:
            continue
        ys.append(LABELS.index(row["state"]))
        prefix = clip.model_copy(
            update={"frames": clip.frames[: row["start"] + 1], "pass_frames": None}
        )
        for name in scores:
            p = forecast(prefix, name)["probabilities"]
            scores[name].append([p[k] for k in LABELS])
    if not ys:
        return dict(flow=dict(flow), results=None)
    y = np.array(ys)
    results = {}
    for name, values in scores.items():
        p = np.array(values)
        rank = np.argsort(-p[:, 0], kind="stable")
        results[name] = dict(
            **loss(p, y), hits=int((y[rank[:10]] == 0).sum()) if len(y) >= 10 else None
        )
    return dict(flow=dict(flow), results=results)


def run(folder, manifest):
    check()
    pins = json.loads(manifest.read_text())
    if (
        not isinstance(pins, dict)
        or len(pins) != 7
        or set(pins) & KNOWN
        or not all(g.isascii() and g.isdecimal() and str(int(g)) == g for g in pins)
    ):
        raise ValueError("Expected seven new canonical game IDs")
    out = {}
    seen = set()
    for game, digest in sorted(pins.items()):
        path = folder / (game + ".json")
        if path.is_symlink() or not path.is_file():
            raise ValueError("Missing or linked game")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("Game digest mismatch")
        group = json.loads(raw)
        if not isinstance(group, list) or not group:
            raise ValueError("Missing plays")
        clips = []
        for row in group:
            if row["game"] != game:
                raise ValueError("Game ID mismatch")
            clip = Screen.model_validate(row["clip"])
            stop = min([76, len(clip.frames), *(clip.pass_frames or [])])
            signature = hashlib.sha256(
                json.dumps(clip.frames[:stop], sort_keys=True).encode()
            ).digest()
            if (game, clip.id) in seen or signature in seen:
                raise ValueError("Duplicate play")
            seen.update([(game, clip.id), signature])
            clips.append(clip)
        out[game] = evaluate(clips)
    groups = [r["results"] for r in out.values()]
    if any(not r or r["count"]["hits"] is None for r in groups):
        return dict(games=out, status="insufficient support")
    delta = {
        k: mean(r["expanded"][k] - r["count"][k] for r in groups) for k in ("log", "brier", "hits")
    }
    wins = sum(r["expanded"]["log"] < r["count"]["log"] for r in groups)
    passed = delta["log"] < 0 and delta["brier"] < 0 and delta["hits"] >= 0 and wins >= 5
    return dict(games=out, expanded_minus_count=delta, log_wins=wins, criterion_met=passed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.folder, args.manifest), indent=2))
