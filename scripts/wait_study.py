"""WT1. Observed waiting intervals, film queues and movement sensitivity."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

import numpy as np
from pass_study import GAMES, ROOT, clips, noise, read

from rotate.screens.film import ROLES
from rotate.screens.unthrown import OPTIONS, estimate, mask, paths, positions

REPORT = ROOT / "artifacts/validation/wt1.json"
MAN = ROOT / "artifacts/manifests/wt1.json"
HORIZONS = (5, 10, 15, 20, 25)


def active(w, t):
    return w["start"] <= t and (w["end"] is None or w["end"] > t)


def quality(w, e, t):
    j = OPTIONS.index(w["role"])
    return tuple(float(e[k][t - 5, j]) for k in ("margin", "score", "gap"))


def wait(ws, e, n, delay):
    if not ws:
        return {"state": "none"}
    start = ws[0]["start"]
    initial = [w for w in ws if w["start"] == start]
    first = max(initial, key=lambda w: quality(w, e, start)[:2])
    t = start + delay
    end = first["end"]
    lost = end is not None and end <= t
    if t >= n:
        return {"state": "early_loss" if lost else "unknown"}
    if not lost:
        return {"state": "persist"}
    now = [w for w in ws if active(w, t)]
    if any(w["role"] == first["role"] for w in now):
        return {"state": "reopen"}
    new = [w for w in now if w["fresh"] and w["start"] > end]
    if not new:
        return {"state": "existing" if now else "multiple" if len(initial) > 1 else "empty"}
    old = quality(first, e, start)
    # A higher margin alone cannot compensate for a worse lane.
    candidates = [quality(w, e, t) for w in new]
    best = max((q for q in candidates if q[1] >= old[1]), default=None)
    delta = None if best is None else best[0] - old[0]
    return dict(
        state="better" if delta is not None and delta >= 0.10 else "other",
        margin_gain=delta,
    )


def extract(root, g):
    events, frames, canon, errors = read(root, g)
    tables = defaultdict(lambda: defaultdict(list))
    for key in (
        "chances",
        "picks",
        "passes",
        "touches",
        "shots",
        "turnovers",
        "fouls",
        "drives",
        "off_ball_screens",
    ):
        for r in events[key]:
            tables[r["id" if key == "chances" else "chanceId"]][key].append(r)
    flow = Counter()
    for cid, d in tables.items():
        if not d["picks"]:
            continue
        p = min(d["picks"], key=lambda a: a["frame"])
        for seq, target, _, pts in clips(d, frames, canon, flow):
            t = p["frame"]
            h, s = canon(p["ballhandlerId"]), canon(p["screenerId"])
            c = d["chances"][0]
            ids = [
                h,
                s,
                *sorted(set(map(canon, c["offPlayerIds"])) - {h, s}),
                *sorted(map(canon, c["defPlayerIds"])),
            ]
            x = positions(seq)
            err = np.asarray(
                [[errors[t + i][pid] for pid in ids] for i in range(min(26, len(x)))], float
            )
            shots = sorted(
                (a for a in d["shots"] if a["startFrame"] > t), key=lambda a: a["startFrame"]
            )
            e = estimate(x)
            ws, groups = paths(mask(e))
            yield dict(
                g=g,
                key=hashlib.sha256(f"WT1/{g}/{cid}".encode()).hexdigest(),
                x=x,
                err=err,
                target=target,
                points=pts,
                shot=shots[0]["shotQuality"] if shots else None,
                coverage=p["scrDefType"] or "unknown",
                e=e,
                ws=ws,
                chain=len(groups) < len(ws),
                results={j: wait(ws, e, len(x), j) for j in HORIZONS},
                passed=any(a["startFrame"] == t + len(seq) for a in d["passes"]) and len(seq) < 76,
                drives=[
                    (a["startFrame"] - t, a["endFrame"] - t)
                    for a in d["drives"]
                    if canon(a["ballhandlerId"]) == h and a["endFrame"] is not None
                ],
                screens=[a["frame"] - t for a in d["off_ball_screens"]],
            )
    if flow != json.loads((ROOT / "artifacts/validation/ac1.json").read_text())[g]["flow"]:
        raise ValueError("Population drift")


def counts(rows, j):
    states = Counter(r["results"][j]["state"] for r in rows)
    n = len(rows) - states["none"]
    return dict(
        total=len(rows),
        initial=n,
        complete=n - states["unknown"] - states["early_loss"],
        unknown_pass=sum(r["passed"] and r["results"][j]["state"] == "unknown" for r in rows),
        chains=sum(r["chain"] for r in rows),
        duration_frames=duration(rows),
        states=dict(states),
        bounds=[states["persist"], states["persist"] + states["unknown"]],
        gain_counts=[
            sum(
                v is not None and v >= tol
                for v in (r["results"][j].get("margin_gain") for r in rows)
            )
            for tol in (0, 0.1, 0.2)
        ],
    )


def outcomes(rows):
    by = defaultdict(list)
    for r in rows:
        by[r["results"][15]["state"]].append(r)
    out = {}
    for k, group in by.items():
        if k in ("early_loss", "unknown", "none"):
            continue
        shots = [r["shot"] for r in group if r["shot"] is not None]
        out[k] = dict(
            n=len(group),
            points=sum(r["points"] for r in group),
            shots=len(shots),
            quality_sum=round(sum(shots), 6),
            targets=sum(r["target"] is not None for r in group),
        )
    return out


def duration(rows):
    lower = upper = 0
    for r in rows:
        if not r["ws"]:
            continue
        t = r["ws"][0]["start"]
        first = max(
            (w for w in r["ws"] if w["start"] == t), key=lambda w: quality(w, r["e"], t)[:2]
        )
        if first["end"] is None:
            lower += min(25, len(r["x"]) - 1 - t)
            upper += 25
        else:
            lower += min(25, first["end"] - t)
            upper += min(25, first["end"] - t)
    return [lower, upper]


def partition(rows):
    coverage = defaultdict(list)
    for r in rows:
        coverage[r["coverage"]].append(r)
    return {k: counts(v, 15) for k, v in sorted(coverage.items())}


def links(ok):
    ws, groups = paths(ok)
    return len(ws) - len(groups)


def scores(x, err, key):
    if len(x) != 26 or err.shape != (26, 10):
        raise ValueError("Prefix mismatch")
    varied = noise(x, err, 50, 1, np.random.default_rng(int(key[:16], 16)))
    if varied is None:
        return None
    e = estimate(x)
    return dict(
        gap=float(max(e["gap"][-1])),
        close=float(max((e["gap"][-6] - e["gap"][-1]) * 5)),
        lane=float(max(e["lane"][-1])),
        pressure=-float(min(e["pressure"][-1][e["gap"][-1] > 6], default=3)),
        chain=links(mask(e)),
        stable=mean(links(a) for a in mask(estimate(varied))),
    )


def queue(rows):
    pool = []
    for r in rows:
        if len(r["x"]) < 41:
            continue
        s = scores(r["x"][:26], r["err"], r["key"])
        if s is None:
            continue
        gap = r["e"]["gap"]
        hit = bool(((gap[20] > 6) & (gap[21:36].min(axis=0) <= 6)).any())
        pool.append((r["key"], s, hit))
    n = len(pool)
    if n < 10:
        raise ValueError("Insufficient film support")
    hits = sum(p[2] for p in pool)
    methods = list(pool[0][1])
    orders = {k: sorted(pool, key=lambda p: (-p[1][k], p[0])) for k in methods}
    orders["sample"] = sorted(
        pool, key=lambda p: hashlib.sha256(("random" + p[0]).encode()).hexdigest()
    )
    budgets = {
        str(b): dict(
            random=b * hits / n, **{k: sum(p[2] for p in order[:b]) for k, order in orders.items()}
        )
        for b in (5, 10, 20)
        if b <= n
    }
    return dict(
        eligible=n,
        short=sum(len(r["x"]) < 41 for r in rows),
        missing=sum(len(r["x"]) >= 41 for r in rows) - n,
        hits=hits,
        budgets=budgets,
        with_link=sum(p[1]["chain"] > 0 for p in pool),
    ), {k: [p[0] for p in order[:10]] for k, order in orders.items()}


def paired(games):
    out = {}
    for b in ("5", "10", "20"):
        rows = [g["queue"]["budgets"][b] for g in games.values() if b in g["queue"]["budgets"]]
        if len(rows) < 2:
            continue
        effects = {}
        for k in ("chain", "stable"):
            effects[k] = {}
            for base in ("random", "gap", "close", "lane", "chain", "pressure"):
                if k == base:
                    continue
                diff = [r[k] - r[base] for r in rows]
                omit = [mean(diff[:i] + diff[i + 1 :]) for i in range(len(rows))]
                effects[k][base] = dict(
                    delta=mean(diff), wins=sum(v > 0 for v in diff), omit=[min(omit), max(omit)]
                )
        out[b] = dict(
            games=len(rows), means={k: mean(r[k] for r in rows) for k in rows[0]}, effects=effects
        )
    return out


def movement(rows):
    from rotate.screens.decision import affected

    out = {"opening": Counter(), "expiry": Counter()}
    for r in rows:
        x = r["x"]
        for w in r["ws"]:
            j = OPTIONS.index(w["role"])
            for k, t in [("opening", w["start"] if w["fresh"] else None), ("expiry", w["end"])]:
                if t is None:
                    continue
                counts = out[k]
                counts["total"] += 1
                changed = affected(x, t, j)
                counts["handler"] += "H" in changed
                counts["receiver"] += w["role"] in changed
                counts["screener"] += j == 0
                counts["during_drive"] += any(a <= t <= b for a, b in r["drives"])
                counts["near_offball_screen"] += any(0 <= t - a <= 5 for a in r["screens"])
                defenders = [ROLES.index(a) for a in changed if a.islower()]
                counts["defender"] += bool(defenders)
                counts["several_defenders"] += len(defenders) > 1
                counts["neither"] += not changed
                before, after = x[t - 5, j + 1], x[t, j + 1]
                rim = np.array([40.7 * np.sign(x[0, :, 0].sum()), 0])
                distance = np.linalg.norm
                if w["role"] in changed:
                    kind = (
                        "stationary"
                        if distance(after - before) < 0.5
                        else "toward_rim"
                        if distance(before - rim) - distance(after - rim) >= 0.5
                        else "other_move"
                    )
                    counts[kind] += 1
                for i in defenders:
                    diff = distance(x[t - 5, i] - before) - distance(x[t, i] - before)
                    counts[
                        "approach" if diff > 0.5 else "retreat" if diff < -0.5 else "lateral"
                    ] += 1
    return out


def run(root, folder=None):
    from review_wait import packet

    allrows = []
    games = {}
    for g in GAMES:
        rows = list(extract(root, g))
        q, orders = queue(rows)
        games[g] = dict(
            horizons={str(j): counts(rows, j) for j in HORIZONS},
            coverage=partition(rows),
            outcomes=outcomes(rows),
            queue=q,
            movement=movement(rows),
        )
        if folder:
            packet(folder / g, rows, {k: v for k, v in orders.items() if k != "pressure"})
        allrows.extend(rows)
    moves = {
        k: dict(sum((Counter(g["movement"][k]) for g in games.values()), Counter()))
        for k in ("opening", "expiry")
    }
    return dict(
        games=games,
        horizons={str(j): counts(allrows, j) for j in HORIZONS},
        coverage=partition(allrows),
        outcomes=outcomes(allrows),
        queues=paired(games),
        movement=moves,
    )


FILES = (
    "docs/experiment_contracts/WT1.md",
    "scripts/wait_study.py",
    "scripts/review_wait.py",
    "src/rotate/screens/decision.py",
    "src/rotate/screens/decision.html",
    "artifacts/manifests/pt1.json",
    "artifacts/validation/wt1.json",
    "docs/decision.html",
    "docs/study_b/pass-demo.json",
)


def fingerprints():
    return {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in FILES}


def verify(data):
    if set(data["games"]) != set(GAMES) or paired(data["games"]) != data["queues"]:
        raise ValueError("Queue reconciliation failed")
    for block in [data, *data["games"].values()]:
        first = block["horizons"]["15"]
        if (
            sum(r["total"] for r in block["coverage"].values()) != first["total"]
            or sum(r["n"] for r in block["outcomes"].values()) != first["complete"]
        ):
            raise ValueError("Incomplete strata")
        last = [10000, 10000]
        for j in HORIZONS:
            r = block["horizons"][str(j)]
            a = Counter(r["states"])
            if (
                sum(a.values()) != r["total"]
                or r["initial"] != r["total"] - a["none"]
                or r["complete"] != r["initial"] - a["early_loss"] - a["unknown"]
                or r["bounds"] != [a["persist"], a["persist"] + a["unknown"]]
                or any(u > v for u, v in zip(r["bounds"], last, strict=True))
                or r["gain_counts"][1] != a["better"]
            ):
                raise ValueError("Waiting horizon mismatch")
            last = r["bounds"]
        if "queue" in block:
            q = block["queue"]
            if q["eligible"] + q["short"] + q["missing"] != first["total"]:
                raise ValueError("Selection support mismatch")
    for j, r in data["horizons"].items():
        if sum(
            (Counter(g["horizons"][j]["states"]) for g in data["games"].values()), Counter()
        ) != Counter(r["states"]):
            raise ValueError("Game totals mismatch")
    r = data["horizons"]["15"]
    if (r["total"], r["initial"], r["chains"], data["movement"]["expiry"]["total"]) != (
        692,
        664,
        130,
        797,
    ):
        raise ValueError("PT1 population mismatch")


def check():
    from pass_study import check as parent

    parent()
    if fingerprints() != json.loads(MAN.read_text())["sha256"]:
        raise ValueError("WT1 file drift")
    d = json.loads(REPORT.read_text())
    verify(d)
    return d


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path)
    p.add_argument("--private", type=Path)
    args = p.parse_args()
    if args.private and not args.data:
        p.error("Supply the authorized data root")
    if args.data:
        if args.private and args.private.exists():
            p.error("Choose a new, private folder")
        results = run(args.data, args.private)
        verify(results)
        if REPORT.exists() and results != json.loads(REPORT.read_text()):
            raise ValueError("Rerun differs from saved evidence")
        print(json.dumps(results, indent=2, allow_nan=False))
    else:
        print(json.dumps(check()["horizons"], indent=2))
