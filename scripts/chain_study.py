"""AC1. Verify the saved study or rebuild it from the seven AW1 input directories."""

import argparse
import csv
import gzip
import hashlib
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from advantage_study import GAMES, PINS, ROOT
from window_benchmark import check as audit_windows

from rotate.screens.chains import Rule, clearance, episodes, link, motion, signals
from rotate.screens.events import classify_picks

REPORT = ROOT / "artifacts/validation/ac1.json"
RULES = dict(
    base=Rule(),
    interior=Rule(trim=True),
    short=Rule(delay=5),
    long=Rule(delay=15),
    tight=Rule(5),
    wide=Rule(7),
    no_lane=Rule(lane=0),
    spacing=Rule(spacing=True),
)
N = 2000


def read(root, g):
    if g not in GAMES or (root / g).is_symlink():
        raise ValueError("Unsupported game")
    folder = root / g
    for name, digest in json.loads(PINS.read_text())[g].items():
        path = folder / name
        if path.is_symlink() or path.parent != folder:
            raise ValueError("Unexpected input")
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                raise ValueError("Input mismatch")
    with (folder / "player_id_aliases.csv").open() as f:
        aliases = {r["player_id"]: r["canonical_player_id"] for r in csv.DictReader(f)}

    def canon(x):
        return aliases.get(str(x), str(x))

    events = json.loads((folder / f"{g}_dynamic_events.json").read_text())
    needed = {p["frame"] + i for p in events["picks"] for i in range(76)}
    frames = {}
    with gzip.open(folder / f"{g}_tracking_data.jsonl.gz", "rt") as f:
        for line in f:
            r = json.loads(line)
            t = r["frameIdx"]
            if t not in needed:
                continue
            positions = {}
            for p in r["homePlayers"] + r["awayPlayers"]:
                key = canon(p["playerId"])
                if key in positions or t in frames:
                    raise ValueError("Duplicate identity or frame")
                positions[key] = p["xyz"][:2]
            frames[t] = r["period"], r["wallClock"], positions
    return events, frames, canon


def clips(events, frames, canon, flow):
    seen = set()
    chances = {c["id"]: c for c in events["chances"]}
    tables = {name: defaultdict(list) for name in ("passes", "touches")}
    for name, table in tables.items():
        for row in events[name]:
            table[row["chanceId"]].append(row)
    for item in sorted(classify_picks(events, 4), key=lambda x: x.pick["frame"]):
        p = item.pick
        cid = p["chanceId"]
        if cid in seen:
            flow["later"] += 1
            continue
        seen.add(cid)
        c = chances[cid]
        h, s = canon(p["ballhandlerId"]), canon(p["screenerId"])
        off = set(map(canon, c["offPlayerIds"]))
        defence = set(map(canon, c["defPlayerIds"]))
        if len(off) != 5 or len(defence) != 5 or off & defence or not {h, s} <= off or h == s:
            flow["roles"] += 1
            continue
        roles = dict(
            zip("HSABChsabc", [h, s, *sorted(off - {h, s}), *sorted(defence)], strict=True)
        )
        t = p["frame"]
        end = min(
            t + 76, c["endFrame"] + 1, item.next_frame if item.next_frame is not None else t + 76
        )
        passes = tables["passes"][cid]
        seq = []
        target = None
        reason = "boundary"
        for i in range(t, end):
            starts = [x for x in passes if x["startFrame"] == i]
            if starts:
                reason = "pass"
                if len(starts) == 1 and starts[0]["complete"] and canon(starts[0]["passerId"]) == h:
                    target = canon(starts[0]["receiverId"])
                break
            if [
                canon(x["playerId"])
                for x in tables["touches"][cid]
                if x["startFrame"] <= i < x["endFrame"]
            ] != [h] or any(
                x["startFrame"] < i and (x["endFrame"] is None or i < x["endFrame"]) for x in passes
            ):
                reason = "control"
                break
            reason = "tracking"
            if i not in frames:
                break
            period, clock, points = frames[i]
            if (
                period != frames[t][0]
                or abs(clock - frames[t][1] - 40 * (i - t)) > 2
                or any(k not in points for k in roles.values())
            ):
                break
            f = {r: points[k] for r, k in roles.items()}
            if any(not (abs(x) <= 46 and abs(y) <= 24.7) for x, y in f.values()) or min(
                x for x, y in f.values()
            ) < 0 < max(x for x, y in f.values()):
                break
            seq.append(f)
            reason = "boundary"
        if len(seq) < 8:
            flow["excluded_" + reason] += 1
            continue
        flow["included_" + reason] += 1
        yield (
            seq,
            next((k for k, v in roles.items() if v == target and k in "SABC"), None),
            item.shot and item.shot["shotQuality"],
            c["ptsScored"],
        )


def fresh(ws, k):
    return [w["start"] for w in ws if w["fresh"] and w["role"] != k]


def hit(starts, t, d):
    return any(t < x <= t + d for x in starts)


def active(ws, k, t):
    return sum(
        w["role"] != k and w["start"] <= t and (w["end"] is None or t < w["end"]) for w in ws
    )


def controls(plays, d, seed):
    rng = random.Random(seed)
    null = [0] * N
    count = obs = matched = paired = 0
    expected = 0.0
    for i, (ws, n) in enumerate(plays):
        anchors = [(w["end"], w["role"]) for w in ws if w["end"] is not None and w["end"] + d < n]
        if not anchors:
            continue
        by_shift = [0] * (n - 10)
        for t, k in anchors:
            count += 1
            times = fresh(ws, k)
            yes = hit(times, t, d)
            obs += yes
            for shift in range(n - 10):
                by_shift[shift] += hit([10 + (x - 10 + shift) % (n - 10) for x in times], t, d)
            a = active(ws, k, t)
            pool = [
                hit(fresh(v, k), t, d)
                for j, (v, size) in enumerate(plays)
                if i != j
                and t + d < size
                and active(v, k, t) == a
                and not any(w["role"] == k and w["end"] == t for w in v)
            ]
            if pool:
                matched += 1
                paired += yes
                expected += mean(pool)
        for b in range(N):
            null[b] += by_shift[int(rng.random() * len(by_shift))]
    return dict(
        eligible=count,
        observed=obs,
        matched=matched,
        paired=paired,
        expected=round(expected, 8),
        null=null,
    )


def measure(inputs, g):
    flow = Counter()
    plays = {k: [] for k in RULES}
    total = Counter()
    lengths = Counter()
    outcomes = defaultdict(Counter)
    for seq, target, quality, pts in clips(*inputs, flow):
        n = len(seq)
        rows = {r: signals(seq, r) for r in (5, 6, 7)}
        for name, rule in RULES.items():
            plays[name].append((episodes(rows[rule.radius], rule), n))
        ws = plays["base"][-1][0]
        paths = link(ws, 10)
        total["frames"] += n - 7
        total["with_window"] += bool(ws)
        total["with_chain"] += any(len(path) > 1 for path in paths)
        for w in ws:
            t = w["end"]
            k = w["role"]
            total["windows"] += 1
            total["fresh"] += w["fresh"]
            total["visible_frames"] += (t if t is not None else n) - w["start"]
            if t is None:
                total["used" if k == target else "other_pass" if target else "unresolved"] += 1
                continue
            total["expired"] += 1
            receiver, defence = motion(seq[t - 5], seq[t], k)
            total["receiver_milli"] += round(receiver * 1000)
            total["defence_milli"] += round(defence * 1000)
            total["nearest_changed"] += (
                len(
                    {
                        min("hsabc", key=lambda x: math.dist(f[k], f[x]))
                        for f in [seq[t - 5], seq[t]]
                    }
                )
                > 1
            )
            x = rows[6][t - 5][k]
            if x["gap"] > 6 and x["lane"] <= 2:
                total["interior_loss"] += x["interior"] <= 2
                old, now = seq[t - 5], seq[t]
                start = clearance(old, k)
                moved = clearance({**old, "H": now["H"], k: now[k]}, k)
                held = clearance({**now, "H": old["H"], k: old[k]}, k)
                attack = (moved - start + x["lane"] - held) / 2
                total["lane_attack_milli"] += round(1000 * attack)
                total["lane_defence_milli"] += round(1000 * (x["lane"] - start - attack))
            total[
                "spacing_loss" if x["gap"] <= 6 else "lane_loss" if x["lane"] <= 2 else "clock_loss"
            ] += 1
        for path in paths:
            lengths[str(len(path))] += 1
            if len(path) > 1:
                last = ws[path[-1]]["end"]
                total["chain_frames"] += (last if last is not None else n) - ws[path[0]]["start"]
                total["chain_used"] += last is None and target == ws[path[-1]]["role"]
        for group, stop in [("all", n), ("two", 51)]:
            if n < stop:
                continue
            linked = any(len(path) > 1 and ws[path[1]]["start"] < stop for path in paths)
            o = outcomes[group + ("_chain" if linked else "_rest")]
            o["plays"] += 1
            o["points"] += pts
            if quality is not None:
                o["shots"] += 1
                o["quality"] += quality
    results = {}
    for key, rule in RULES.items():
        r = controls(plays[key], rule.delay, int(g))
        r["linked"] = sum(
            any(len(path) > 1 for path in link(ws, rule.delay)) for ws, n in plays[key]
        )
        results[key] = r
    return dict(flow=flow, totals=total, lengths=lengths, outcomes=dict(outcomes), rules=results)


def run(root):
    audit_windows()
    games = {}
    for g in GAMES:
        print(g, file=sys.stderr, flush=True)
        games[g] = measure(read(root, g), g)
    return games


def scoring(games, group):
    """Exact paired whole-game percentile bootstrap, retaining unequal group sizes."""
    from itertools import combinations_with_replacement

    pairs = [
        (g["outcomes"].get(group + "_chain", {}), g["outcomes"].get(group + "_rest", {}))
        for g in games.values()
    ]
    dist = Counter()
    for sample in combinations_with_replacement(range(7), 7):
        weight = math.factorial(7) // math.prod(math.factorial(n) for n in Counter(sample).values())
        rates = []
        for j in (0, 1):
            n = sum(pairs[i][j].get("plays", 0) for i in sample)
            if not n:
                raise ValueError("No scoring support")
            rates.append(sum(pairs[i][j]["points"] for i in sample) / n)
        dist[rates[0] - rates[1]] += weight
    cumulative = 0
    bounds = []
    for delta in sorted(dist):
        cumulative += dist[delta]
        while len(bounds) < 2 and cumulative * 40 >= (1, 39)[len(bounds)] * 7**7:
            bounds.append(delta)
    return bounds


def summary(games):
    if set(games) != set(GAMES):
        raise ValueError("Incorrect AC1 game set")
    sums = {}
    for key in ("flow", "totals", "lengths"):
        combined = Counter()
        for g in games.values():
            combined.update(g[key])
        sums[key] = combined
    for g in games.values():
        t = Counter(g["totals"])
        plays = sum(v for k, v in g["flow"].items() if k.startswith("included"))
        if (
            t["windows"] != sum(int(k) * v for k, v in g["lengths"].items())
            or t["expired"] + t["used"] + t["other_pass"] + t["unresolved"] != t["windows"]
            or t["expired"] != t["lane_loss"] + t["clock_loss"] + t["spacing_loss"]
            or g["rules"]["base"]["linked"] != t["with_chain"]
            or sum(o["plays"] for k, o in g["outcomes"].items() if k.startswith("all_")) != plays
        ):
            raise ValueError("Inconsistent AC1 ledger")
    outcomes = {}
    for key in ("all_chain", "all_rest", "two_chain", "two_rest"):
        o = Counter()
        for g in games.values():
            o.update(g["outcomes"].get(key, {}))
        outcomes[key] = dict(
            o,
            ppc=o["points"] / o["plays"],
            mean_quality=o["quality"] / o["shots"] if o["shots"] else None,
        )
    sums["outcomes"] = outcomes
    sums["scoring_intervals"] = {key: scoring(games, key) for key in ("all", "two")}
    tables = {}
    for key in RULES:
        records = [games[g]["rules"][key] for g in GAMES]
        for r in records:
            if not (
                0 <= r["paired"] <= r["observed"] <= r["eligible"]
                and 0 <= r["expected"] <= r["matched"] <= r["eligible"]
                and len(r["null"]) == N
                and all(0 <= v <= r["eligible"] for v in r["null"])
            ):
                raise ValueError("Invalid control")
        null = sorted(map(sum, zip(*(r["null"] for r in records), strict=True)))
        tab = {k: sum(x[k] for x in records) for k in records[0] if k != "null"}
        tab.update(
            shifted=mean(null),
            interval=[null[49], null[1949]],
            omit=[
                (tab["observed"] - r["observed"] - mean(null) + mean(r["null"]))
                / (tab["eligible"] - r["eligible"])
                for r in records
            ],
        )
        tables[key] = tab
    sums["rules"] = tables
    return sums


FILES = (
    "scripts/chain_study.py",
    "src/rotate/screens/chains.py",
    "docs/experiment_contracts/AC1.md",
    "artifacts/validation/ac1.json",
    "artifacts/manifests/aw2.json",
)


def check():
    audit_windows()
    pins = json.loads((ROOT / "artifacts/manifests/ac1.json").read_text())
    if pins["sha256"] != {k: hashlib.sha256((ROOT / k).read_bytes()).hexdigest() for k in FILES}:
        raise ValueError("AC1 manifest mismatch")
    return summary(json.loads(REPORT.read_text()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path)
    args = parser.parse_args()
    result = check()
    if args.data and run(args.data) != json.loads(REPORT.read_text()):
        raise ValueError("AC1 reproduction mismatch")
    print(json.dumps(result, indent=2, allow_nan=False))
