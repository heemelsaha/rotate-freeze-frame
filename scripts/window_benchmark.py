"""AW2. Evaluate film review yield, ranking and timing errors without fitting any models."""

import json
import math
import sys
from collections import Counter
from statistics import median

from advantage_study import GAMES, ROOT, TRAIN, audit, decisions, read_game

from rotate.screens.advantage import DEFENCE, AdvantageWindow
from rotate.screens.priority import METHODS, rank, scores

REPORT = ROOT / "artifacts/validation/aw2.json"
BUDGETS = (5, 10, 20)


def clip(labels):
    values = set(labels.values())
    if values - {"closed", "unknown", "lasted"}:
        raise ValueError("Invalid closure outcome")
    if not values:
        raise ValueError("No open option")
    return "closed" if "closed" in values else "unknown" if "unknown" in values else "lasted"


def auc(pairs):
    # Mann–Whitney statistic. Low scores indicate closure, and ties receive half credit.
    known = [(score, label) for score, label in pairs if label != "unknown"]
    positives = [s for s, y in known if y == "closed"]
    negatives = [s for s, y in known if y == "lasted"]
    if not positives or not negatives:
        return None
    wins = sum((p < n) + 0.5 * (p == n) for p in positives for n in negatives)
    return round(wins / (len(positives) * len(negatives)), 8)


def queues(features, labels, budget):
    if len(features) != len(labels) or budget < 1:
        raise ValueError("Invalid budget or labels")
    order = {m: rank(features, m)[:budget] for m in METHODS}
    if any(len(v) != budget for v in order.values()):
        raise ValueError("Insufficient plays")
    selected = {m: {i for i, k in picks} for m, picks in order.items()}
    result = {}
    for m, picks in order.items():
        chosen = selected[m]
        other = selected["gap"]
        result[m] = dict(
            plays=dict(Counter(clip(labels[i]) for i in chosen)),
            receiver=dict(Counter(labels[i][k] for i, k in picks)),
            overlap=len(chosen & other),
            unique_unknown=sum(clip(labels[i]) == "unknown" for i in chosen - other),
            gap_unique_unknown=sum(clip(labels[i]) == "unknown" for i in other - chosen),
        )
    return result


def timing(events):
    passes = [
        (p["distance"], (p["endFrame"] - p["startFrame"]) / 25)
        for p in events["passes"]
        if p["complete"]
        and not p["inbounds"]
        and not p["backcourt"]
        and p["endFrame"] is not None
        and p["endFrame"] > p["startFrame"]
        and (p["distance"] or 0) >= 5
    ]
    shots = [
        s["releaseTime"]
        for s in events["shots"]
        if s["catchAndShoot"] and (s["releaseTime"] or 0) > 0
    ]
    return passes, shots


def errors(passes, shots, constant):
    def summarize(values):
        return dict(
            n=len(values),
            absolute=round(sum(abs(x) for x in values), 8),
            signed=round(sum(values), 8),
            within_200ms=sum(abs(x) <= 0.200000001 for x in values),
        )

    return dict(
        flight=summarize([d / 53 - t for d, t in passes]),
        constant=summarize([constant - t for _, t in passes]),
        release=summarize([0.8 - t for t in shots]),
    )


def sustained(player, future):
    streak = 0
    for f in future[:25]:
        hit = min(math.dist(f[player], f[k]) for k in DEFENCE) <= 6
        streak = streak + 1 if hit else 0
        if streak >= 3:
            return "closed"
    return "unknown" if len(future) < 25 else "lasted"


def measure(events, frames, aliases):
    model = AdvantageWindow()
    features = []
    labels = []
    persistent = []
    release = []
    pools = {k: [] for k in ("second", "release")}
    flow = Counter()
    for seq, *_ in decisions(events, frames, aliases, flow):
        opts = scores(seq[:6])
        if not opts:
            continue
        features.append(opts)
        observed = {}
        ends = {}
        for k, values in opts.items():
            e = model.estimate(seq[:6], k)
            for name, n in [("second", 25), ("release", e["frames"])]:
                outcome = model.observe(dict(e, frames=n), seq[6:])["result"]
                pools[name].append((values, outcome))
                if name == "second":
                    observed[k] = outcome
                else:
                    ends[k] = outcome
        labels.append(observed)
        persistent.append({k: sustained(k, seq[6:]) for k in opts})
        release.append(ends)
    diagnostics = {}
    for name, items in pools.items():
        diagnostics[name] = dict(
            counts=dict(Counter(y for _, y in items)),
            auc={m: auc([(v[m], y) for v, y in items]) for m in METHODS},
        )
    return dict(
        flow=dict(flow),
        sensitivity=dict(
            sustained=queues(features, persistent, 10), release=queues(features, release, 10)
        ),
        all_plays=dict(Counter(map(clip, labels))),
        endpoints=diagnostics,
        budgets={str(b): queues(features, labels, b) for b in BUDGETS},
    )


def run(root):
    audit()
    raw = {}
    games = {}
    for g in GAMES:
        print(g, file=sys.stderr, flush=True)
        events, frames, aliases = read_game(root, g)
        raw[g] = timing(events)
        games[g] = measure(events, frames, aliases)
        del frames
    constant = median(t for g in TRAIN for _, t in raw[g][0])
    for g in GAMES:
        games[g]["errors"] = errors(*raw[g], constant)
    return dict(games=games, constant=constant)


def interval(deltas):
    """Exact empirical paired game bootstrap by convolution, including repeated games."""
    dist = Counter({0: 1})
    for _ in deltas:
        nxt = Counter()
        for value, count in dist.items():
            for d in deltas:
                nxt[value + d] += count
        dist = nxt
    cumulative = 0
    limits = []
    for value in sorted(dist):
        cumulative += dist[value]
        while len(limits) < 2 and cumulative * 40 >= (1, 39)[len(limits)] * len(deltas) ** len(
            deltas
        ):
            limits.append(value / len(deltas))
    return limits


def summary(rows):
    from statistics import mean

    games = rows["games"]
    out = {}
    for b in BUDGETS:
        group = {}
        for method in METHODS:
            cells = [g["budgets"][str(b)][method] for g in games.values()]
            delta = [
                c["plays"].get("closed", 0) - g["budgets"][str(b)]["gap"]["plays"].get("closed", 0)
                for c, g in zip(cells, games.values(), strict=True)
            ]
            group[method] = dict(
                plays=dict(sum((Counter(c["plays"]) for c in cells), Counter())),
                receiver=dict(sum((Counter(c["receiver"]) for c in cells), Counter())),
                overlap=sum(c["overlap"] for c in cells),
                differences=dict(zip(games, delta, strict=True)),
                per_game=mean(delta),
                bootstrap=interval(delta),
                omit=[(sum(delta) - d) / (len(delta) - 1) for d in delta],
                bounds=[
                    sum(delta) - sum(c["gap_unique_unknown"] for c in cells),
                    sum(delta) + sum(c["unique_unknown"] for c in cells),
                ],
            )
        out[str(b)] = group
    out["sensitivity"] = {
        k: {
            m: dict(
                sum((Counter(g["sensitivity"][k][m]["plays"]) for g in games.values()), Counter())
            )
            for m in METHODS
        }
        for k in ("sustained", "release")
    }
    out["random_per_ten"] = 10 * mean(
        g["all_plays"].get("closed", 0) / sum(g["all_plays"].values()) for g in games.values()
    )
    out["auc"] = {
        e: {m: mean(g["endpoints"][e]["auc"][m] for g in games.values()) for m in METHODS}
        for e in ("second", "release")
    }
    for split, ids in (("training", TRAIN), ("validation", ("188630",)), ("pilot", ("114243",))):
        out[split] = {}
        for key in ("flight", "constant", "release"):
            v = [games[i]["errors"][key] for i in ids]
            n = sum(x["n"] for x in v)
            out[split][key] = dict(
                n=n,
                mae=sum(x["absolute"] for x in v) / n,
                bias=sum(x["signed"] for x in v) / n,
                within=sum(x["within_200ms"] for x in v) / n,
            )
    return out


def verify(rows):
    from advantage_study import REPORT as original

    ref = json.loads(original.read_text())["games"]
    if set(rows["games"]) != set(GAMES):
        raise ValueError("Unexpected game set")
    for name, g in rows["games"].items():
        base = Counter(ref[name]["settings"]["base"])
        if g["flow"] != ref[name]["flow"] or sum(g["all_plays"].values()) != base["with_open"]:
            raise ValueError("AW1 population mismatch")
        for endpoint in ("release", "second"):
            c = Counter(g["endpoints"][endpoint]["counts"])
            if sum(c.values()) != base["short"] + base["fits"] or (
                endpoint == "release"
                and any(
                    c[k] != base["short_" + k] + base["fits_" + k]
                    for k in ("lasted", "closed", "unknown")
                )
            ):
                raise ValueError("AW1 endpoint mismatch")
            if any(not 0 <= g["endpoints"][endpoint]["auc"][m] <= 1 for m in METHODS):
                raise ValueError("Invalid discrimination")
        tables = [(b, g["budgets"][str(b)]) for b in BUDGETS]
        tables.extend((10, g["sensitivity"][k]) for k in ("sustained", "release"))
        for b, table in tables:
            for m in METHODS:
                v = table[m]
                for k in ("plays", "receiver"):
                    if (
                        sum(v[k].values()) != b
                        or set(v[k]) - {"closed", "lasted", "unknown"}
                        or any(type(n) is not int or n < 0 for n in v[k].values())
                    ):
                        raise ValueError("Invalid review queue")
                if not (
                    0 <= v["overlap"] <= b
                    and 0 <= v["unique_unknown"] <= b - v["overlap"]
                    and 0 <= v["gap_unique_unknown"] <= b - v["overlap"]
                    and v["plays"].get("closed", 0) >= v["receiver"].get("closed", 0)
                ):
                    raise ValueError("Invalid pairing")
    return summary(rows)


def check():
    import hashlib

    pins = json.loads((ROOT / "artifacts/manifests/aw2.json").read_text())
    if set(pins["sha256"]) != set(
        "src/rotate/screens/priority.py scripts/window_benchmark.py "
        "docs/experiment_contracts/AW2.md artifacts/validation/aw2.json "
        "artifacts/manifests/aw1.json".split()
    ):
        raise ValueError("Incomplete AW2 manifest")
    for path, digest in pins["sha256"].items():
        if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != digest:
            raise ValueError(f"AW2 drift: {path}")
    audit()
    return verify(json.loads(REPORT.read_text()))


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path)
    args = parser.parse_args()
    result = check()
    if args.data and run(args.data) != json.loads(REPORT.read_text()):
        raise ValueError("AW2 reproduction mismatch")
    print(json.dumps(result, indent=2, allow_nan=False))
