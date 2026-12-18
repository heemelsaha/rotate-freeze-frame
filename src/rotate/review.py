"""Compute aggregate help and timing audits without writing private positions."""

import csv
import json
import math
from collections import Counter
from pathlib import Path
from rotate.screens.exposure import ExposureAudit, sensitivity
from rotate.screens.events import NON_TERMINAL
from rotate.study import positions, measure_game
from rotate.batch import summarize
from rotate.screens.film import Screen


def select(rows):
    lost = Counter()
    kept = {}
    for r in rows:
        if not r["usable"] or "help" not in r or "50" not in r["help_variants"]:
            lost["unavailable anchors"] += 1
        elif r["next_class"] in NON_TERMINAL or r["frames_to_next"] is None:
            lost["nonterminal"] += 1
        elif r["frames_to_next"] <= 50:
            lost["early or boundary event"] += 1
        else:
            key = r["chance_id"]
            if key in kept:
                lost["repeated chance"] += 1
                if kept[key]["frame"] >= r["frame"]:
                    continue
            kept[key] = r
    return sorted(kept.values(), key=lambda x: x["frame"]), lost


def windows(directory: Path):
    with (directory / "player_id_aliases.csv").open(newline="") as stream:
        aliases = {
            row["player_id"]: row["canonical_player_id"]
            for row in csv.DictReader(stream)
        }
    rows = measure_game(directory, aliases)
    selected, excluded = select(rows)
    needed = {
        r["frame"] + i for r in selected for i in range(min(54, r["frames_to_next"]))
    }
    clocks = {}
    frames = positions(directory, directory.name, aliases, needed, clocks)
    events = json.loads(
        (directory / f"{directory.name}_dynamic_events.json").read_text()
    )
    picks = {p["id"]: p for p in events["picks"]}
    if len(picks) != len(events["picks"]):
        raise ValueError("Repeated pick ID")
    plays = []
    provider = []
    for n, row in enumerate(selected):
        start = row["frame"]
        pick = picks[row["pick_id"]]
        ids = {}
        for k, field in zip(
            "HShs",
            ("ballhandlerId", "screenerId", "ballhandlerDefId", "screenerDefId"),
            strict=True,
        ):
            key = str(pick[field])
            ids[k] = aliases.get(key, key)
        for role, (attacker, defender) in zip(
            "ABC", sorted(row["pairs"].items()), strict=True
        ):
            ids[role] = attacker
            ids[role.lower()] = defender
        if len(set(ids.values())) != 10:
            excluded["ambiguous roles"] += 1
            continue
        coords = []
        for i in range(min(54, row["frames_to_next"])):
            t = start + i
            if t not in frames or not set(ids.values()) <= frames[t].keys():
                reason = "missing frame or player"
                break
            period, clock = clocks[t]
            if (
                period != clocks[start][0]
                or not math.isfinite(clock)
                or abs(clock - clocks[start][1] - 40 * i) > 2
            ):
                reason = "period or video clock"
                break
            frame = {
                k: [-row["side"] * frames[t][v][0][0], -frames[t][v][0][1]]
                for k, v in ids.items()
            }
            if any(not -46 <= x <= 0 or abs(y) > 24.7 for x, y in frame.values()):
                reason = "outside half court"
                break
            coords.append(frame)
        if len(coords) < 51:
            excluded[reason] += 1
            continue
        item = Screen(id=f"play-{n}", frames=coords).model_dump()
        plays.append(item)
        if row["provider_matchup"]:
            provider.append(item)
    if not plays:
        raise ValueError("No eligible two-second windows")
    return plays, dict(
        input=len(rows),
        exclusions=dict(excluded),
        hc1=dict(
            settings=sensitivity(plays),
            provider=ExposureAudit().evaluate(provider) if provider else None,
        ),
    )


def review(directories):
    games = {}
    details = {}
    for folder in directories:
        if folder.name in games:
            raise ValueError("Repeated game")
        games[folder.name], details[folder.name] = windows(folder)
    return {"timing": summarize(games), "exposure": details}
