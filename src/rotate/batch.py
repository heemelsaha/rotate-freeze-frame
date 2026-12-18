"""Read role-labelled 25 Hz sequences from long CSV or JSON, keeping games separate."""

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from rotate.screens.exposure import ExposureAudit
from rotate.screens.film import ROLES, Screen, TimingAudit


def long_csv(path: Path, units="ft", hoop="left"):
    if units not in ("ft", "m") or hoop not in ("left", "right"):
        raise ValueError("Expected ft or m and left or right")
    scale = (1 if units == "ft" else 1 / 0.3048) * (1 if hoop == "left" else -1)
    table = defaultdict(lambda: defaultdict(lambda: defaultdict(dict)))
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        columns = {"game", "screen", "frame", "role", "x", "y"}
        if set(rows.fieldnames or []) != columns or len(rows.fieldnames) != len(
            columns
        ):
            raise ValueError("Expected game,screen,frame,role,x,y")
        for r in rows:
            if (
                None in r
                or not all(r.values())
                or not r["frame"].isascii()
                or not r["frame"].isdigit()
            ):
                raise ValueError("Incomplete row or invalid frame")
            points = table[r["game"]][r["screen"]][int(r["frame"])]
            if r["role"] in points or r["role"] not in set(ROLES):
                raise ValueError("Unknown or duplicated role")
            points[r["role"]] = [float(r["x"]) * scale, float(r["y"]) * scale]
    games = {}
    for g, plays in table.items():
        games[g] = []
        for key, frames in plays.items():
            if sorted(frames) != list(range(len(frames))):
                raise ValueError("Missing frame")
            games[g].append(
                Screen(
                    id=key, frames=[frames[i] for i in range(len(frames))]
                ).model_dump()
            )
    return games


def summarize(games):
    if not isinstance(games, dict) or not games:
        raise ValueError("Expected a nonempty game mapping")
    out = {}
    for name, rows in games.items():
        if (
            not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", name)
            or not isinstance(rows, list)
            or not rows
        ):
            raise ValueError("Invalid game or empty list")
        seen = set()
        counts = Counter()
        complete = changed = always = 0
        for row in rows:
            s = TimingAudit().evaluate([row]).data["screens"][0]
            if s["id"] in seen:
                raise ValueError("Repeated screen within game")
            seen.add(s["id"])
            counts[s["result"]] += 1
            t = s["stress"]["timing"]
            if t["available"] == 49:
                complete += 1
                changed += int(t["result_changed"] > 0)
                always += int(t["results"]["Reversal"] == 49)
        out[name] = dict(
            screens=len(seen),
            results=dict(counts),
            full_support=complete,
            changed=changed,
            always_reversed=always,
            help=ExposureAudit().evaluate(rows),
        )
    total = sum(v["screens"] for v in out.values())
    reversals = [v["results"].get("Reversal", 0) for v in out.values()]
    return dict(
        games=out,
        screens=total,
        pooled_reversal_rate=sum(reversals) / total,
        equal_game_reversal_rate=sum(
            n / v["screens"] for n, v in zip(reversals, out.values(), strict=True)
        )
        / len(out),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--units", choices=["m", "ft"], default="ft")
    p.add_argument("--hoop", choices=["left", "right"], default="left")
    args = p.parse_args()
    if args.source.suffix.lower() == ".csv":
        games = long_csv(args.source, args.units, args.hoop)
    else:
        if args.units != "ft" or args.hoop != "left":
            p.error("JSON requires feet with the hoop on the left")
        games = json.loads(args.source.read_text())
        if isinstance(games, list):
            games = {"single": games}
    print(json.dumps(summarize(games), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
