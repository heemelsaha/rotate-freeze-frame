"""PT1. Unused pre-pass options, tracking sensitivity and whole-game prediction."""

import argparse
import csv
import gzip
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from itertools import combinations_with_replacement
from pathlib import Path
from statistics import mean, median

import numpy as np
from advantage_study import GAMES, PINS, ROOT
from chain_study import REPORT as AC1
from chain_study import check as old_check
from chain_study import clips
from window_benchmark import timing

from rotate.screens.unthrown import OPTIONS, estimate, mask, paths, positions

REPORT = ROOT / "artifacts/validation/pt1.json"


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
    needed.update(
        p["startFrame"] - i
        for p in events["passes"]
        if not p["inbounds"] and not p["backcourt"]
        for i in range(1, 7)
    )
    frames = {}
    errors = {}
    with gzip.open(folder / f"{g}_tracking_data.jsonl.gz", "rt") as f:
        for line in f:
            r = json.loads(line)
            t = r["frameIdx"]
            if t not in needed:
                continue
            positions = {}
            errors[t] = {}
            for p in r["homePlayers"] + r["awayPlayers"]:
                key = canon(p["playerId"])
                if key in positions or t in frames:
                    raise ValueError("Duplicate identity or frame")
                errors[t][key] = p.get("predError")
                positions[key] = p["xyz"][:2]
            frames[t] = r["period"], r["wallClock"], positions
    return events, frames, canon, errors


def extract(root, g):
    events, frames, canon, errors = read(root, g)
    tables = defaultdict(lambda: defaultdict(list))
    for name in ["chances", "picks", "passes", "touches", "shots", "turnovers", "fouls"]:
        for r in events[name]:
            tables[r["id" if name == "chances" else "chanceId"]][name].append(r)
    flow = Counter()
    rows = []
    for d in tables.values():
        if not d["picks"]:
            continue
        p = min(d["picks"], key=lambda q: q["frame"])
        c = d["chances"][0]
        for seq, target, _, points in clips(d, frames, canon, flow):
            h, s = canon(p["ballhandlerId"]), canon(p["screenerId"])
            ids = [
                h,
                s,
                *sorted(set(map(canon, c["offPlayerIds"])) - {h, s}),
                *sorted(map(canon, c["defPlayerIds"])),
            ]
            start = p["frame"]
            x = positions(seq)
            assert all(list(x[0, i]) == frames[start][2][pid] for i, pid in enumerate(ids))
            err = [[errors[start + t][pid] for pid in ids] for t in range(min(51, len(seq)))]
            passing = [
                a
                for a in d["passes"]
                if a["startFrame"] == start + len(seq) and canon(a["passerId"]) == h
            ]
            attempt = None
            if len(passing) == 1 and len(seq) < 76 and passing[0]["complete"] is not None:
                a = passing[0]
                receiver = canon(a["receiverId"]) if a["complete"] else None
                if receiver in ids[1:5]:
                    attempt = (ids.index(receiver) - 1, int(a["complete"]))
            ctx = dict(
                off=str(c["offTeamId"]),
                opp=str(c["defTeamId"]),
                period=str(p["period"]),
                clock=p["gameClock"],
                shot=p["shotClock"],
                start=c["startType"],
                score=abs(c["homeStartScore"] - c["awayStartScore"]),
            )
            rows.append(
                dict(
                    g=g,
                    x=x,
                    err=np.asarray(err, dtype=float),
                    target=target,
                    attempt=attempt,
                    y=points,
                    ctx=ctx,
                    bhr=p["bhrDefType"],
                    scr=p["scrDefType"],
                )
            )
    if flow != json.loads(AC1.read_text())[g]["flow"]:
        raise ValueError("Population drift")
    return rows, timing(events), attempts(events, frames, canon)


def chain(ok):
    ws, chains = paths(ok)
    return any(len(c) > 1 for c in chains)


def noise(x, errors, draws, rho, rng):
    valid = np.isfinite(errors) & (errors >= 0)
    if not valid.any(axis=0).all():
        return None
    sigma = np.nanmedian(np.where(valid, errors, np.nan), axis=0) / math.sqrt(-2 * math.log(0.1))
    a = rng.normal(size=(draws, len(x) if rho < 1 else 1, 10, 2))
    if rho < 1:
        for i in range(1, len(x)):
            a[:, i] = rho * a[:, i - 1] + math.sqrt(1 - rho * rho) * a[:, i]
    return x + a * sigma[:, None]


def sensitivity(rows, g):
    out = {}
    for label, draws, rho in [("offset", 200, 1), ("drift", 50, 0.98)]:
        rng = np.random.default_rng(int(g) + 20261218 + draws)
        yes = np.zeros(draws, dtype=int)
        new = np.zeros_like(yes)
        pts = np.zeros(draws)
        base = Counter()
        for r in rows:
            x = r["x"][:51]
            perturbed = noise(x, r["err"], draws, rho, rng)
            if perturbed is None:
                base["excluded"] += 1
                continue
            base["n"] += 1
            base["points"] += r["y"]
            linked = chain(mask(estimate(x)))
            base["linked"] += linked
            flags = np.asarray([chain(m) for m in mask(estimate(perturbed))])
            yes += flags
            new += flags * (not linked)
            pts += flags * r["y"]
        out[label] = dict(base=base, linked=yes.tolist(), new=new.tolist(), points=pts.tolist())
    return out


def movement(x, ws, groups):
    counts = Counter()
    for group in groups:
        for a, b in zip(group, group[1:], strict=False):
            t, u = ws[a]["end"], ws[b]["start"]
            i, j = OPTIONS.index(ws[a]["role"]), OPTIONS.index(ws[b]["role"])
            altered = np.repeat(x[None, : u + 1], 5, axis=0)
            for d in range(5):
                altered[d, t - 5 :, 5 + d] = x[t - 5, 5 + d]
            results = [paths(m)[0] for m in mask(estimate(altered))]

            # Require the first window to have been active and the successor inactive
            # immediately before the respective confirmation runs, then test exact times.
            def on(windows, k, v):
                return any(
                    w["role"] == OPTIONS[k]
                    and w["start"] <= v
                    and (w["end"] is None or w["end"] > v)
                    for w in windows
                )

            left = {d for d, v in enumerate(results) if on(v, i, t - 1) and on(v, i, t)}
            right = {d for d, v in enumerate(results) if not on(v, j, u - 1) and not on(v, j, u)}
            kind = (
                "shared"
                if left & right
                else "distinct"
                if left and right
                else "end"
                if left
                else "start"
                if right
                else "neither"
            )
            counts[kind] += 1
            counts["links"] += 1
            if left & right:

                def towards(d, k, t=t, u=u):
                    anchor = x[t - 5, k + 1]
                    return np.linalg.norm(x[t - 5, d + 5] - anchor) - np.linalg.norm(
                        x[u, d + 5] - anchor
                    )

                counts["toward_first_away_second"] += any(
                    towards(d, i) > 0 and towards(d, j) < 0 for d in left & right
                )
    return counts


def report_plays(rows):
    totals = Counter()
    moves = Counter()
    attempted = []
    for r in rows:
        x = r["x"]
        e = estimate(x)
        ws, groups = paths(mask(e))
        for key, windows in [("motion", ws), ("fixed", paths(mask(e, True))[0])]:
            if r["target"] is not None:
                dest = [w for w in windows if w["role"] == r["target"]]
                lost = any(w["end"] is not None for w in dest)
                live = any(w["end"] is None for w in dest)
                status = (
                    "reopened"
                    if live and lost
                    else "expired"
                    if lost
                    else "active"
                    if live
                    else "never"
                )
                totals[key + "_" + status] += 1
        totals["plays"] += 1
        totals["chains"] += sum(len(group) > 1 for group in groups)
        totals["linked"] += any(len(group) > 1 for group in groups)
        totals["had_expiry"] += any(w["end"] is not None for w in ws)
        totals["had_window"] += bool(ws)
        totals["windows"] += len(ws)
        ends = [w for w in ws if w["end"] is not None]
        if ends:
            first = min(ends, key=lambda w: (w["end"], OPTIONS.index(w["role"])))
            totals["tied"] += sum(w["end"] == first["end"] for w in ws) > 1
            totals["first_reopened_pass"] += r["target"] == first["role"] and any(
                w["role"] == first["role"] and w["end"] is None for w in ws
            )
            totals["later_same"] += r["target"] == first["role"]
            totals["no_target"] += r["target"] is None
            totals["first_replaced"] += any(
                w["fresh"] and w["role"] != first["role"] and w["start"] > first["end"] for w in ws
            )
            totals["first_supported"] += first["end"] + 10 < len(x)
            totals["first_soon"] += first["end"] + 10 < len(x) and any(
                w["fresh"]
                and w["role"] != first["role"]
                and first["end"] < w["start"] <= first["end"] + 10
                for w in ws
            )
        for w in ws:
            k = w["role"]
            if w["end"] is not None:
                totals["expired"] += 1
                totals["later_target"] += k == r["target"]
                totals["replaced"] += any(
                    z["fresh"] and z["start"] > w["end"] and z["role"] != k for z in ws
                )
            else:
                totals[
                    "used" if k == r["target"] else "other" if r["target"] else "unresolved"
                ] += 1
        moves.update(movement(x, ws, groups))
        if r["attempt"] is not None:
            k, y = r["attempt"]
            attempted.append((e["score"][-1, k], e["lane"][-1, k], y))
        if len(x) >= 51:
            flag = chain(mask({k: v[:46] for k, v in e.items()}))
            for q in [1, 2]:
                alt = chain(mask(estimate(x[:51], reach=q)))
                totals[f"reach{q}"] += alt
                totals[f"flip{q}"] += alt != flag
    passcheck = dict(n=len(attempted), completed=sum(y for _, _, y in attempted))
    for j, name in enumerate(["moving", "static"]):
        pairs = [
            (a[j] > b[j]) + 0.5 * (a[j] == b[j])
            for a in attempted
            if a[2]
            for b in attempted
            if not b[2]
        ]
        passcheck[name] = float(mean(pairs)) if pairs else None
    return dict(totals=totals, movement=moves, attempts=passcheck)


def collect(root):
    old_check()
    rows = []
    clocks = {}
    games = {}
    by_game = {}
    for g in GAMES:
        print(g, file=sys.stderr, flush=True)
        group, clocks[g], (by_game[g], ledger) = extract(root, g)
        games[g] = report_plays(group)
        games[g]["pass_exclusions"] = ledger
        eligible = [r for r in group if len(r["x"]) >= 51]
        games[g]["mc"] = sensitivity(eligible, g)
        rows.extend(eligible)
    for g in GAMES:
        speed, _ = calibrate(clocks, [j for j in GAMES if j != g])
        games[g]["all_passes"] = pass_fold(by_game, g, speed)
    return rows, clocks, games


STAGES = (
    "intercept",
    "flag_only",
    "context",
    "space",
    "pressure",
    "feasibility",
    "windows",
    "chains",
    "static_windows",
    "static_chains",
)


def features(x, speed, release):
    e = estimate(x[:51], speed, release)
    features = {}
    for key in ["gap", "pressure", "flight", "margin", "lane", "score"]:
        a = e[key]
        features[key] = [a.mean(), a.max(), a[-1].mean(), a[-1].max()]
    space = features["gap"] + features["flight"]
    pressure = space + features["pressure"] + features["margin"]
    model = pressure + features["lane"] + features["score"]
    out = dict(intercept=[], context=[], space=space, pressure=pressure, feasibility=model)
    for static, prefix in [(False, ""), (True, "static_")]:
        ws, groups = paths(mask(e, static))
        durations = [(w["end"] or 51) - w["start"] for w in ws]
        counts = [
            len(ws),
            sum(durations),
            max(durations, default=0),
            sum(w["end"] is not None for w in ws),
        ]
        longest = max(map(len, groups), default=0)
        out[prefix + "windows"] = model + counts
        out[prefix + "chains"] = model + counts + [int(longest > 1), len(ws) - len(groups), longest]
    out["flag_only"] = [out["chains"][-3]]
    return out


def design(rows, train, adjust=False):
    cols = []
    for key in ("off", "opp", "period", "start", *(["g", "bhr", "scr"] if adjust else [])):
        values = np.array([str((r if key in ("g", "bhr", "scr") else r["ctx"])[key]) for r in rows])
        cols.extend((values == v).astype(float) for v in sorted(set(values[train])))
    for key in ["clock", "shot", "score"]:
        values = np.array([r["ctx"][key] for r in rows], dtype=float)
        missing = ~np.isfinite(values)
        values[missing] = np.nanmedian(values[train])
        cols.extend([missing.astype(float), standardize(values, train)])
    return np.column_stack(cols)


def standardize(x, train):
    sd = x[train].std(axis=0)
    return (x - x[train].mean(axis=0)) / np.where(sd > 1e-9, sd, 1.0)


def fit(x, y, penalty=10, free_last=False):
    m = np.column_stack([np.ones(len(y)), x])
    d = np.full(m.shape[1], float(penalty))
    d[0] = 0
    if free_last:
        d[-1] = 0
    return np.linalg.solve(m.T @ m + np.diag(d), m.T @ y)


def calibrate(clocks, train_games):
    return (
        median(d / t for g in train_games for d, t in clocks[g][0]),
        median(t for g in train_games for t in clocks[g][1]),
    )


def fold(rows, train_games, speed, release):
    train = np.array([r["g"] in train_games for r in rows])
    if not train.any() or train.all():
        raise ValueError("Require disjoint whole games")
    ctx = design(rows, train)
    stats = [features(r["x"], speed, release) for r in rows]
    y = np.array([r["y"] for r in rows], dtype=float)
    errors = {}
    for stage in STAGES:
        z = np.array([s[stage] for s in stats], dtype=float)
        x = np.column_stack([ctx, standardize(z, train)])
        if stage == "intercept":
            x = x[:, :0]
        beta = fit(x[train], y[train])
        pred = beta[0] + x[~train] @ beta[1:]
        errors[stage] = round(float(np.mean((pred - y[~train]) ** 2)), 10)
    return dict(n=int(sum(~train)), speed=speed, release=release, mse=errors)


def association(rows):
    out = {}
    y = np.array([r["y"] for r in rows], dtype=float)
    train = np.ones(len(y), dtype=bool)
    ctx = design(rows, train, True)
    stats = [features(r["x"], 53, 0.8) for r in rows]
    for key in ["chains", "static_chains"]:
        flag = np.array([s[key][-3] for s in stats], dtype=bool)
        if flag.all() or not flag.any():
            raise ValueError("Missing group")

        def contrast(x, flag=flag):
            return round(float(fit(np.column_stack([x, flag]), y, free_last=True)[-1]), 8)

        out[key] = dict(
            n=len(y),
            linked=int(flag.sum()),
            points=float(y.sum()),
            linked_points=float(y[flag].sum()),
            raw=float(y[flag].mean() - y[~flag].mean()),
            adjusted=contrast(ctx),
            with_geometry=contrast(
                np.column_stack(
                    [ctx, standardize(np.array([s["feasibility"] for s in stats]), train)]
                )
            ),
        )
    return out


def finish(rows, clocks, games):
    if set(games) != set(GAMES) or len(rows) != 320:
        raise ValueError("Landmark mismatch")
    for g in GAMES:
        train = [j for j in GAMES if j != g]
        games[g]["fold"] = fold(rows, train, *calibrate(clocks, train))
        games[g]["omit"] = association([r for r in rows if r["g"] != g])
    return dict(
        games=games, association=association(rows), reference_clock=calibrate(clocks, GAMES)
    )


def interval(values):
    if len(values) != 7:
        raise ValueError("Need all seven folds")
    bins = Counter()
    for sample in combinations_with_replacement(range(7), 7):
        n = math.factorial(7) // math.prod(math.factorial(m) for m in Counter(sample).values())
        bins[sum(values[i] for i in sample) / 7] += n
    bounds = []
    total = 0
    for value, n in sorted(bins.items()):
        total += n
        while len(bounds) < 2 and total * 40 >= (1, 39)[len(bounds)] * 7**7:
            bounds.append(value)
    return bounds


def summary(result):
    games = result["games"]
    if set(games) != set(GAMES):
        raise ValueError("Unexpected games")
    out = dict(association=result["association"])
    for key in ["totals", "movement"]:
        out[key] = dict(sum((Counter(r[key]) for r in games.values()), Counter()))
    for g in games.values():
        a = g["totals"]
        if a["windows"] != sum(a.get(k, 0) for k in ("expired", "used", "other", "unresolved")):
            raise ValueError("Window accounting")
        t = Counter(a)
        for prefix in ("fixed_", "motion_"):
            if (
                sum(t[prefix + v] for v in ("active", "expired", "reopened", "never"))
                != g["attempts"]["n"]
            ):
                raise ValueError("Completion population drift")
        if t["motion_reopened"] + t["motion_active"] != t["used"]:
            raise ValueError("Duplicate targeted window")
        movement_counts = Counter(g["movement"])
        if (
            sum(movement_counts[k] for k in ("start", "end", "shared", "distinct", "neither"))
            != movement_counts["links"]
        ):
            raise ValueError("Movement mismatch")
        for label, draws in [("offset", 200), ("drift", 50)]:
            mc = g["mc"][label]
            if mc["base"]["n"] + mc["base"].get("excluded", 0) != g["fold"]["n"] or any(
                len(mc[k]) != draws for k in ("linked", "new", "points")
            ):
                raise ValueError("Tracking support mismatch")
        if set(g["fold"]["mse"]) != set(STAGES):
            raise ValueError("Missing comparison")
    if out["totals"]["plays"] != 692 or sum(g["fold"]["n"] for g in games.values()) != 320:
        raise ValueError("AC1 mismatch")
    out["attempts"] = {k: sum(g["attempts"][k] for g in games.values()) for k in ("n", "completed")}
    valid = [v["attempts"] for v in games.values() if v["attempts"]["moving"] is not None]
    out["attempts"].update(
        games=len(valid),
        **{k: mean(r[k] for r in valid) if valid else None for k in ("moving", "static")},
    )
    out["pass_check"] = {
        k: sum(r["all_passes"][k] for r in games.values()) for k in ("n", "failures")
    }
    for model in ("constant", "lane", "score"):
        out["pass_check"][model] = {
            metric: mean(r["all_passes"][model][metric] for r in games.values())
            for metric in ("logloss", "auc", "brier")
        }
    out["mse"] = {k: mean(r["fold"]["mse"][k] for r in games.values()) for k in STAGES}
    for k in ("chains", "static_chains"):
        delta = [
            r["fold"]["mse"][k] - r["fold"]["mse"][k.replace("chains", "windows")]
            for r in games.values()
        ]
        limits = interval(delta)
        wins = sum(d < 0 for d in delta)
        values = [r["omit"][k]["adjusted"] for r in games.values()]
        out[k] = dict(
            delta=mean(delta),
            bounds=limits,
            wins=wins,
            passes=wins >= 5 and limits[1] < 0,
            omission=[min(values), max(values)],
        )
    for key in ["offset", "drift"]:
        groups = [r["mc"][key] for r in games.values()]
        base = sum((Counter(r["base"]) for r in groups), Counter())
        linked, new, pts = [
            np.sum([r[m] for r in groups], axis=0) for m in ("linked", "new", "points")
        ]
        if not np.all((linked > 0) & (linked < base["n"])):
            raise ValueError("No MC support")
        diff = pts / linked - (base["points"] - pts) / (base["n"] - linked)
        out[key] = dict(
            base=base,
            retention=float((linked - new).mean() / base["linked"]),
            gain=float(new.mean() / (base["n"] - base["linked"])),
            count=np.percentile(linked, [2.5, 50, 97.5]).tolist(),
            contrast=np.percentile(diff, [2.5, 50, 97.5]).tolist(),
        )
    return out


def attempts(events, frames, canon):
    """All available live attempts. Never read a receiver identity."""
    chances = {c["id"]: c for c in events["chances"]}
    ledger = Counter()
    data = []
    for p in events["passes"]:
        if p["backcourt"] or p["inbounds"]:
            continue
        if p["complete"] is None:
            ledger["unknown"] += 1
            continue
        c = chances[p["chanceId"]]
        t = p["startFrame"]
        h = canon(p["passerId"])
        off = set(map(canon, c["offPlayerIds"]))
        defence = set(map(canon, c["defPlayerIds"]))
        if (
            len(off) != 5
            or len(defence) != 5
            or off & defence
            or h not in off
            or t - 6 < c["startFrame"]
        ):
            ledger["support"] += 1
            continue
        ids = [h, *sorted(off - {h}), *sorted(defence)]
        seq = []
        for i in range(t - 6, t):
            if i not in frames:
                break
            period, clock, players = frames[i]
            if (
                period != frames[t - 6][0]
                or abs(clock - frames[t - 6][1] - 40 * (i - t + 6)) > 2
                or not all(k in players for k in ids)
            ):
                break
            seq.append([players[k] for k in ids])
        if len(seq) != 6:
            ledger["tracking"] += 1
            continue
        x = np.array(seq, dtype=float)
        if (
            not np.isfinite(x).all()
            or (np.abs(x) > [46, 24.7]).any()
            or ((x[:, :, 0].min(1) < 0) & (x[:, :, 0].max(1) > 0)).any()
        ):
            ledger["geometry"] += 1
            continue
        data.append((x, int(p["complete"])))
    return data, dict(ledger)


def pass_fold(by_game, game, speed):
    data = [(x, y, g) for g, plays in by_game.items() for x, y in plays]
    train = np.array([g != game for x, y, g in data])
    y = np.array([y for x, y, g in data], dtype=float)
    e = estimate(np.stack([x for x, y, g in data]), speed=speed)
    test = y[~train]
    result = dict(n=len(test), failures=int((1 - test).sum()))
    for name in ("constant", "lane", "score"):
        z = np.zeros(len(data)) if name == "constant" else standardize(e[name][:, 0].mean(1), train)
        m = np.column_stack([np.ones(len(z)), z])
        a, b = m[train], y[train]
        w = np.zeros(2)
        reg = np.diag([0.0, 10.0])
        for _ in range(30):
            p = 1 / (1 + np.exp(-a @ w))
            update = np.linalg.solve(
                a.T @ ((p * (1 - p))[:, None] * a) + reg, a.T @ (p - b) + reg @ w
            )
            w -= update
            if np.max(np.abs(update)) < 1e-10:
                break
        pred = np.clip(1 / (1 + np.exp(-m[~train] @ w)), 1e-12, 1 - 1e-12)
        pairs = pred[test == 1][:, None] - pred[test == 0]
        result[name] = dict(
            logloss=float(-np.mean(test * np.log(pred) + (1 - test) * np.log1p(-pred))),
            brier=float(np.mean((pred - test) ** 2)),
            auc=float(np.mean((pairs > 0) + 0.5 * (pairs == 0))) if pairs.size else None,
        )
    return result


FILES = (
    "scripts/pass_study.py",
    "src/rotate/screens/unthrown.py",
    "docs/experiment_contracts/PT1.md",
    "artifacts/validation/pt1.json",
    "artifacts/manifests/ac1.json",
    "scripts/new_games.py",
)


def check():
    old_check()
    pins = json.loads((ROOT / "artifacts/manifests/pt1.json").read_text())
    if pins["sha256"] != {
        name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in FILES
    }:
        raise ValueError("PT1 changed since measurement")
    return summary(json.loads(REPORT.read_text()))


def compare(a, b):
    if isinstance(b, dict):
        return (
            isinstance(a, dict)
            and a.keys() == b.keys()
            and all(compare(a[k], v) for k, v in b.items())
        )
    if isinstance(b, list):
        return (
            isinstance(a, (list, tuple))
            and len(a) == len(b)
            and all(compare(x, y) for x, y in zip(a, b, strict=True))
        )
    if isinstance(b, float):
        return type(a) in (int, float) and math.isclose(a, b, abs_tol=1e-8, rel_tol=1e-9)
    return a == b


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path)
    args = parser.parse_args()
    out = check()
    if args.data:
        rebuilt = finish(*collect(args.data))
        if not compare(rebuilt, json.loads(REPORT.read_text())):
            raise ValueError("PT1 rerun mismatch")
    print(json.dumps(out, indent=2, allow_nan=False))
