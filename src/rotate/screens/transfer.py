"""Import one centre-origin tracking clip. Each frame must have all ten stable role IDs."""

import argparse
import csv
import json
from pathlib import Path

from rotate.screens.film import ROLES, Screen


def convert(
    source: Path, clip_id: str, unit: str, attack: str, period: int, pass_frame: int | None = None
) -> Screen:
    """Use integer 25 Hz source frames and absolute pass index. Rotate right attacks by 180°."""
    if unit not in ("ft", "m") or attack not in ("left", "right") or period < 1:
        raise ValueError("Invalid conversion settings")
    frames: dict[int, dict[str, list[float]]] = {}
    roster: dict[str, str] = {}
    scale = (1 if unit == "ft" else 1 / 0.3048) * (1 if attack == "left" else -1)
    with source.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["frame", "period", "role", "player", "x", "y"]:
            raise ValueError("Expected frame,period,role,player,x,y")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError("Incomplete or extra field")
            t = int(row["frame"])
            role = row["role"]
            player = row["player"].strip()
            if t < 0 or int(row["period"]) != period or role not in set(ROLES) or not player:
                raise ValueError("Invalid frame, period or role")
            if roster.setdefault(role, player) != player or len(set(roster.values())) != len(
                roster
            ):
                raise ValueError("Unstable or duplicated identity")
            f = frames.setdefault(t, {})
            if role in f:
                raise ValueError("Duplicate role")
            f[role] = [float(row[k]) * scale for k in ("x", "y")]
    if not frames or max(frames) - min(frames) + 1 != len(frames):
        raise ValueError("No frames or skipped frame")
    return Screen(
        id=clip_id,
        frames=[frames[t] for t in sorted(frames)],
        pass_frames=None if pass_frame is None else [pass_frame - min(frames)],
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--id", required=True)
    parser.add_argument("--period", type=int, required=True)
    parser.add_argument("--unit", choices=("ft", "m"), required=True)
    parser.add_argument("--attack", choices=("left", "right"), required=True)
    parser.add_argument("--pass-frame", type=int)
    a = parser.parse_args()
    print(
        json.dumps([convert(a.source, a.id, a.unit, a.attack, a.period, a.pass_frame).model_dump()])
    )


if __name__ == "__main__":
    main()
