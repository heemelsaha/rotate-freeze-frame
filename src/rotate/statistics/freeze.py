"""FZ1. Matched snapshots of previously seen ball screens, with paired game draws."""

import math
from typing import Any

import numpy as np

from rotate.measurement.screens import THIRD, population
from rotate.screens.models import NotConverged
from rotate.screens.summary import Rows, by_game
from rotate.screens.timing import lead
from rotate.statistics.contrast import FEATURES, fit

Record = dict[str, Any]
BLOCK = list[Rows]
FAILURES = (ValueError, NotConverged, FloatingPointError, np.linalg.LinAlgError)


def align(block: BLOCK, end: int, strict: bool = True) -> tuple[BLOCK, Record]:
    maps = [{r["pick_id"]: r for r in rows} for rows in block]
    if any(len(m) != len(rows) for m, rows in zip(maps, block, strict=True)):
        raise ValueError("Duplicate pick")
    common = set.intersection(*(set(m) for m in maps))

    def baseline(r: Record) -> tuple[Any, ...]:
        return (
            r["game"],
            r["chance_id"],
            r["frame"],
            r["next_class"],
            r["frames_to_next"],
            *(f(r) for _, f in FEATURES[:-2]),
        )

    last: dict[tuple[str, str], str] = {}
    boundary = 0
    for key in sorted(common):
        r = maps[0][key]
        if any(baseline(r) != baseline(m[key]) for m in maps[1:]):
            raise ValueError("Outcome or adjustment drift")
        if r["frames_to_next"] is None or r["frames_to_next"] < end:
            raise ValueError("Invalid event timing")
        if strict and r["frames_to_next"] == end:
            boundary += 1
            continue
        pair = (r["game"], r["chance_id"])
        if pair not in last or r["frame"] > maps[0][last[pair]]["frame"]:
            last[pair] = key
    keys = sorted(last.values())
    return [[m[k] for k in keys] for m in maps], dict(
        intersection=len(common),
        boundary=boundary,
        repeated=len(common) - boundary - len(keys),
        retained=len(keys),
    )


def direction(a: Record, band: float) -> int:
    return lead(a["HELP"], a["RELOC"], band)


def shifts(block: BLOCK, band: float) -> Record:
    table = [[0] * 3 for _ in range(3)]
    for a, b in zip(block[0], block[-1], strict=True):
        if a["pick_id"] != b["pick_id"]:
            raise ValueError("Unpaired")
        table[direction(a, band) + 1][direction(b, band) + 1] += 1
    changed = table[0][2] + table[2][0]
    return dict(
        order=["HELP", "unclear", "RELOC"],
        from_to=table,
        flips=changed,
        share=changed / len(block[0]),
        unclear=sum(table[1]) + table[0][1] + table[2][1],
    )


def estimates(block: BLOCK) -> list[float]:
    slopes = [fit(rows) for rows in block]
    return [v for row in slopes for v in row] + [
        y - x for x, y in zip(slopes[0], slopes[-1], strict=True)
    ]


def describe(block: BLOCK) -> Record:
    rows = block[0]
    out = dict(
        n=len(rows), events=sum(r["next_class"] in THIRD for r in rows), games=len(by_game(rows))
    )
    if not rows:
        return {**out, "failed": "empty"}
    try:
        return {**out, "values": estimates(block)}
    except FAILURES as e:
        return {**out, "failed": str(e)}


def verdict(interval: list[float], deletions: list[float], success: int, c: Record) -> str:
    if success < c["minimum_complete"] or len(deletions) != 10:
        return "indeterminate"
    for sign, limit, name in [(1, interval[0], "increase"), (-1, interval[1], "decrease")]:
        if (
            sign * limit > 0
            and sum(sign * v > 0 for v in deletions) >= c["minimum_consistent_deletions"]
        ):
            return name
    return "unresolved"


def paired(groups: list[dict[str, Rows]], keys: list[str]) -> BLOCK:
    return [
        [r | {"game": f"{g}#{i}"} for i, g in enumerate(keys) for r in part[g]] for part in groups
    ]


def analyze(raw: Rows, c: Record, h1: Record) -> Record:
    windows = c["frames"]
    natives = [population(raw, t) for t in windows]
    samples = [s for s, _ in natives]
    native = {}
    for t, (s, flow) in zip(windows, natives, strict=True):
        values = fit(s)
        if not np.allclose(values, h1["sensitivity"]["fits"][str(t)], atol=1e-6, rtol=0):
            raise ValueError("H1 slope drift")
        native[str(t)] = {"flow": flow, "slopes": values}
    block, flow = align(samples, windows[-1])
    groups = [by_game(s) for s in block]
    keys = list(groups[0])
    if len(keys) != 10:
        raise ValueError("Incomplete game support")
    base = describe(block)
    point = base["values"]
    bands = {str(b): shifts(block, b) for b in c["bands_ft"]}
    sd = [
        [
            float(np.std([r[k] for r in rows]) * point[i * 3 + j] / 5)
            for j, k in enumerate(["HELP", "RELOC"])
        ]
        for i, rows in enumerate(block)
    ]
    no_pass = [
        [
            r
            for r in rows
            if r["frames_to_first_pass"] is None or r["frames_to_first_pass"] > windows[-1]
        ]
        for rows in block
    ]
    detected = {
        r["pick_id"]
        for r in block[0]
        if all(r["states"][str(t)]["detected"] for t in [0, *windows])
    }
    variants = {
        "no_pass": describe(no_pass),
        "detected": describe([[r for r in s if r["pick_id"] in detected] for s in block]),
        "include_boundary": describe(align(samples, windows[-1], False)[0]),
    }
    deletions = {g: describe([[r for r in rows if r["game"] != g] for rows in block]) for g in keys}
    rng = np.random.default_rng(c["seed"])
    draws = []
    failed = {}
    for i in range(c["bootstrap"]):
        sample = paired(groups, [keys[j] for j in rng.integers(len(keys), size=len(keys))])
        try:
            draws.append(estimates(sample) + [shifts(sample, c["primary_band_ft"])["share"]])
        except FAILURES as e:
            failed[str(i)] = str(e)
    if not draws:
        raise ValueError(f"All fits failed: {failed}")
    intervals = np.percentile(draws, [2.5, 97.5], axis=0).T.tolist()
    changes = [v["values"][-1] for v in deletions.values() if "values" in v]
    return dict(
        evidence="exploratory FZ1",
        native=native,
        flow=flow,
        common=base,
        columns=[f"{t}_{k}" for t in [*windows, "change"] for k in ["HELP", "RELOC", "D"]],
        per_sd=sd,
        bands=bands,
        variants=variants,
        delete_game=deletions,
        successful=len(draws),
        failed=failed,
        intervals=intervals[:-1],
        flip_interval=intervals[-1],
        ratio=math.exp(point[-1]),
        ratio_interval=list(map(math.exp, intervals[-2])),
        verdict=verdict(intervals[-2], changes, len(draws), c),
    )
