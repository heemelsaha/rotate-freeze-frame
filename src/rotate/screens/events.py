"""Next-event classification for provider picks. Event tables only; no tracking is read."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Any

NON_TERMINAL = frozenset({"pick", "none"})


@dataclass(frozen=True)
class PickEvent:
    pick: dict[str, Any]
    next_class: str
    next_frame: int | None
    shot: dict[str, Any] | None
    first_pass_frame: int | None


def shot_class(shot: dict[str, Any], pick: dict[str, Any], rim_distance_ft: float) -> str:
    if shot["shooterId"] == pick["ballhandlerId"]:
        who = "handler"
    elif shot["shooterId"] == pick["screenerId"]:
        who = "screener"
    else:
        who = "third"
    if shot["three"]:
        return f"{who}_three"
    distance = shot.get("distance")
    at_rim = distance is not None and distance <= rim_distance_ft
    return f"{who}_rim" if at_rim else f"{who}_two"


def classify_picks(
    events: dict[str, list[dict[str, Any]]], rim_distance_ft: float
) -> list[PickEvent]:
    """Classify each pick by the next pick, shot, turnover or non-shooting foul in its chance.

    Ties at one frame resolve pick < shot < turnover < foul. Shooting fouls are represented by
    their shot row, so only fouls without a ``shotId`` are separate events.
    """
    timeline: dict[str, list[tuple[int, int, str, dict[str, Any]]]] = defaultdict(list)
    for row in events.get("picks", []):
        timeline[row["chanceId"]].append((row["frame"], 0, "pick", row))
    for row in events.get("shots", []):
        timeline[row["chanceId"]].append((row["startFrame"], 1, "shot", row))
    for row in events.get("turnovers", []):
        timeline[row["chanceId"]].append((row["frame"], 2, "turnover", row))
    for row in events.get("fouls", []):
        if row.get("shotId") is None:
            timeline[row["chanceId"]].append((row["frame"], 3, "foul", row))
    passes: dict[str, list[int]] = defaultdict(list)
    for row in events.get("passes", []):
        passes[row["chanceId"]].append(row["startFrame"])
    out: list[PickEvent] = []
    for chance_id, items in timeline.items():
        items.sort(key=lambda item: (item[0], item[1]))
        for index, (frame, _, kind, row) in enumerate(items):
            if kind != "pick":
                continue
            following = items[index + 1] if index + 1 < len(items) else None
            shot = None
            if following is None:
                next_class = "none"
            elif following[2] == "shot":
                shot = following[3]
                next_class = shot_class(shot, row, rim_distance_ft)
            else:
                next_class = following[2]
            later = [f for f in passes[chance_id] if f >= frame]
            out.append(
                PickEvent(
                    row,
                    next_class,
                    None if following is None else following[0],
                    shot,
                    min(later) if later else None,
                )
            )
    return out
