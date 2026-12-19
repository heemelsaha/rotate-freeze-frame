"""Rebuild AW1 from seven verified local folders or audit the saved aggregate report."""

import argparse
import csv
import gzip
import hashlib
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

from rotate.screens.advantage import AdvantageWindow
from rotate.screens.events import classify_picks

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "artifacts/validation/aw1.json"
PINS = ROOT / "artifacts/manifests/aw1-inputs.json"
TRAIN = ("114086", "114099", "114169", "179612", "191313")
GAMES = (*TRAIN, "188630", "114243")
SETTINGS = dict(
    base=AdvantageWindow(),
    tight=AdvantageWindow(4),
    wide=AdvantageWindow(8),
    slow=AdvantageWindow(speed=45),
    fast=AdvantageWindow(speed=64),
    quick=AdvantageWindow(preparation=0.68),
    deliberate=AdvantageWindow(preparation=1),
)


def read_game(root, game):
    if game not in GAMES:
        raise PermissionError("Only the seven approved games are eligible")
    directory = root / game
    if directory.is_symlink():
        raise ValueError("Unexpected game link")
    pins = json.loads(PINS.read_text())[game]
    names = (
        game + "_dynamic_events.json",
        game + "_tracking_data.jsonl.gz",
        "player_id_aliases.csv",
    )
    for name in names:
        path = directory / name
        if path.is_symlink():
            raise ValueError("Unexpected file link")
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != pins[name]:
                raise ValueError(f"Changed input {name}")
    with (directory / names[2]).open(newline="") as stream:
        aliases = {r["player_id"]: r["canonical_player_id"] for r in csv.DictReader(stream)}
    events = json.loads((directory / names[0]).read_text())
    needed = {p["frame"] + i for p in events["picks"] for i in range(20, 76)}
    frames = {}
    with gzip.open(directory / names[1], "rt") as stream:
        for line in stream:
            f = json.loads(line)
            t = f["frameIdx"]
            if t not in needed:
                continue
            players = {}
            for p in f["homePlayers"] + f["awayPlayers"]:
                key = str(p["playerId"])
                k = aliases.get(key, key)
                if k in players or t in frames:
                    raise ValueError("Duplicate player or frame")
                players[k] = p["xyz"][:2]
            frames[t] = (f["period"], f["wallClock"], players)
    return events, frames, aliases


def decisions(events, frames, aliases, flow):
    def canon(x):
        return aliases.get(str(x), str(x))

    tables = {}
    for name in ("touches", "passes"):
        table = defaultdict(list)
        for r in events[name]:
            table[r["chanceId"]].append(r)
        tables[name] = table
    chances = {c["id"]: c for c in events["chances"]}
    seen = set()
    for item in sorted(classify_picks(events, 4), key=lambda x: x.pick["frame"]):
        p = item.pick
        cid = p["chanceId"]
        if cid in seen:
            flow["later_pick"] += 1
            continue
        seen.add(cid)
        c = chances[cid]
        t = p["frame"] + 25
        end = min(c["endFrame"] + 1, item.next_frame if item.next_frame is not None else t + 51)
        if t >= end:
            flow["ended"] += 1
            continue
        h, s = canon(p["ballhandlerId"]), canon(p["screenerId"])
        touches = [
            canon(x["playerId"])
            for x in tables["touches"][cid]
            if x["startFrame"] <= t < x["endFrame"]
        ]
        passes = tables["passes"][cid]
        if touches != [h] or any(
            x["startFrame"] <= t and (x["endFrame"] is None or t < x["endFrame"]) for x in passes
        ):
            flow["no_unique_handler"] += 1
            continue
        off = set(map(canon, c["offPlayerIds"]))
        defence = set(map(canon, c["defPlayerIds"]))
        if len(off) != 5 or len(defence) != 5 or off & defence or not {h, s} <= off or h == s:
            flow["roles"] += 1
            continue
        roles = dict(
            zip("HSABChsabc", [h, s, *sorted(off - {h, s}), *sorted(defence)], strict=True)
        )
        seq = []
        for i in range(t - 5, min(end, t + 51)):
            if t not in frames or i not in frames:
                break
            period, clock, points = frames[i]
            if period != frames[t][0] or abs(clock - frames[t][1] - 40 * (i - t)) > 2:
                break
            if any(
                k not in points or not all(math.isfinite(v) for v in points[k])
                for k in roles.values()
            ):
                break
            f = {r: points[k] for r, k in roles.items()}
            if i <= t and (
                min(x for x, y in f.values()) < 0 < max(x for x, y in f.values())
                or any(abs(x) > 46 or abs(y) > 24.7 for x, y in f.values())
            ):
                break
            seq.append(f)
        if len(seq) < 6:
            flow["tracking_or_halfcourt"] += 1
            continue
        flow["eligible"] += 1
        first = min(
            (x for x in passes if t < x["startFrame"] < min(t + 26, end)),
            key=lambda x: x["startFrame"],
            default=None,
        )
        target = None
        if first and first["complete"] and canon(first["passerId"]) == h:
            target = canon(first["receiverId"])
        shot = item.shot
        yield (
            seq,
            roles,
            target,
            shot and canon(shot["shooterId"]),
            shot and shot["shotQuality"],
            c["ptsScored"],
        )


def tally(model, decision, counts):
    seq, roles, target, shooter, quality, points = decision
    options = [model.estimate(seq[:6], k) for k in "ABC"]
    opened = [e for e in options if e["open"]]
    counts["plays"] += 1
    counts["with_open"] += bool(opened)
    counts["with_time"] += any(e["fits"] for e in opened)
    counts["multiple"] += len(opened) >= 2
    if not opened:
        return
    widest = max(opened, key=lambda e: e["gap"])
    best = max(opened, key=lambda e: e["margin"])
    if len(opened) >= 2:
        if (
            sum(math.isclose(best["margin"], e["margin"]) for e in opened) > 1
            or sum(math.isclose(widest["gap"], e["gap"]) for e in opened) > 1
        ):
            counts["ties"] += 1
        elif widest != best:
            counts["different"] += 1
            if model == SETTINGS["base"]:
                pair = [model.observe(e, seq[6:])["result"] for e in (widest, best)]
                counts["pair_" + "_".join(pair)] += 1
                counts["both_bounded"] += int(widest["bounded"] and best["bounded"])
            counts["widest_shorter"] += int(not widest["fits"] and best["fits"])
    for e in opened:
        who = roles[e["player"]]
        label = "fits" if e["fits"] else "short"
        counts[label] += 1
        counts[label + "_received"] += int(target == who)
        counts[label + "_shot"] += int(shooter == who)
        result = model.observe(e, seq[6:])["result"]
        counts[label + "_" + result] += 1
        if model == SETTINGS["base"]:
            band = (
                "6-8"
                if e["gap"] <= 8
                else "8-10"
                if e["gap"] <= 10
                else "10-12"
                if e["gap"] <= 12
                else "12+"
            )
            counts[band + "_" + label + "_" + result] += 1
        if result != "unknown":
            actual = result == "lasted"
            counts["correct"] += int(e["fits"] == actual)
            counts["gap_correct"] += int((e["gap"] > 8) == actual)
            counts["static_correct"] += int(actual)
    group = "time" if best["fits"] else "no_time"
    counts[group + "_plays"] += 1
    counts[group + "_points"] += points
    if quality is not None:
        counts[group + "_rated"] += 1
        counts[group + "_quality"] += quality


def run(root):
    games = {}
    speeds = []
    releases = []
    for g in GAMES:
        print(g, file=sys.stderr, flush=True)
        events, frames, aliases = read_game(root, g)
        if g in TRAIN:
            speeds.extend(
                p["distance"] * 25 / (p["endFrame"] - p["startFrame"])
                for p in events["passes"]
                if p["complete"]
                and not p["inbounds"]
                and not p["backcourt"]
                and p["endFrame"] is not None
                and p["endFrame"] > p["startFrame"]
                and (p["distance"] or 0) >= 5
            )
            releases.extend(
                s["releaseTime"]
                for s in events["shots"]
                if s["catchAndShoot"] and s["releaseTime"] and s["releaseTime"] > 0
            )
        flow = Counter()
        cells = {k: Counter() for k in SETTINGS}
        for d in decisions(events, frames, aliases, flow):
            for k, m in SETTINGS.items():
                tally(m, d, cells[k])
        if sum(flow.values()) != len(events["picks"]):
            raise ValueError("Incomplete ledger")
        games[g] = dict(flow=flow, settings=cells)
        del frames
    return dict(
        games=games,
        calibration={
            k: [len(v), *statistics.quantiles(v, n=4)]
            for k, v in (("speed", speeds), ("release", releases))
        },
    )


def total(games, key="base"):
    return sum((Counter(g["settings"][key]) for g in games.values()), Counter())


def stats(c):
    def rate(k):
        n = c[k + "_lasted"] + c[k + "_closed"]
        if not n:
            raise ValueError("Unsupported persistence group")
        return c[k + "_lasted"] / n

    n = sum(c[g + "_" + r] for g in ["fits", "short"] for r in ["lasted", "closed"])
    return dict(
        known=n,
        unknown=c["fits"] + c["short"] - n,
        positive=rate("fits"),
        short=rate("short"),
        difference=rate("fits") - rate("short"),
        adverse_difference=c["fits_lasted"] / c["fits"]
        - (c["short_lasted"] + c["short_unknown"]) / c["short"],
        accuracy=c["correct"] / n,
        always_open=c["static_correct"] / n,
        gap_only=c["gap_correct"] / n,
    )


def verify(data):
    games = data["games"]
    if set(games) != set(GAMES) or sum(sum(g["flow"].values()) for g in games.values()) != 1036:
        raise ValueError("Wrong games or screen count")
    if round(data["calibration"]["speed"][2]) != 53 or data["calibration"]["release"][2] != 0.8:
        raise ValueError("Review timing calibration")
    for g in games.values():
        if set(g["settings"]) != set(SETTINGS):
            raise ValueError("Incomplete sensitivity analysis")
        for k, cells in g["settings"].items():
            c = Counter(cells)
            if (
                c["plays"] != g["flow"]["eligible"]
                or c["fits"] + c["short"] > 3 * c["plays"]
                or c["correct"] != c["fits_lasted"] + c["short_closed"]
                or c["static_correct"] != c["fits_lasted"] + c["short_lasted"]
                or c["with_time"] != c["time_plays"]
                or c["time_plays"] + c["no_time_plays"] != c["with_open"]
                or c["different"] > c["multiple"]
                or min(c.values()) < 0
            ):
                raise ValueError("AW1 ledger drift")
            for group in ("fits", "short"):
                if (
                    sum(c[group + "_" + outcome] for outcome in ("lasted", "closed", "unknown"))
                    != c[group]
                ):
                    raise ValueError("Lost candidate")
                if k == "base":
                    for result in ("lasted", "closed", "unknown"):
                        name = group + "_" + result
                        if (
                            sum(c[band + "_" + name] for band in ("6-8", "8-10", "10-12", "12+"))
                            != c[name]
                        ):
                            raise ValueError("Starting gap totals differ")
            if (
                k == "base"
                and sum(v for key, v in c.items() if key.startswith("pair_")) != c["different"]
            ):
                raise ValueError("Pair totals differ")
    return dict(
        counts=total(games),
        settings={k: stats(total(games, k)) for k in SETTINGS},
        by_game={k: stats(total({k: v})) for k, v in games.items()},
        omitted={k: stats(total({i: v for i, v in games.items() if i != k})) for k in games},
    )


def audit():
    manifest = json.loads((ROOT / "artifacts/manifests/aw1.json").read_text())
    for name, digest in manifest["sha256"].items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"AW1 source or evidence changed: {name}")
    return verify(json.loads(REPORT.read_text()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, help="Parent of seven authorized local game folders")
    args = parser.parse_args()
    result = audit()
    if args.data and run(args.data) != json.loads(REPORT.read_text()):
        raise ValueError("Fresh measurement differs from AW1 report")
    print(json.dumps(result, indent=2, allow_nan=False))
