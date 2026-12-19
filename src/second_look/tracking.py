"""Provider adapters for a preselected, single-screen basketball clip."""

from collections.abc import Iterable, Mapping
from math import isfinite
from operator import index
from typing import Any

from rotate.screens.film import ROLES, Screen


def _seconds(value):
    return float(value.total_seconds() if hasattr(value, "total_seconds") else value)


def from_records(
    records: Iterable[Mapping[str, Any]],
    *,
    roles: Mapping[str, str],
    clip_id: str,
    units: str,
    attack: str,
    origin: str = "center",
    pass_frame: int | None = None,
) -> Screen:
    """Read frame-ordered long records. Time is elapsed seconds, pass_frame is a source ID.

    The first frame must be the screen. The role map is role -> stable player ID.
    Coordinates keep the provider's transverse axis. Corner origin is the lower left
    of a 28 by 15 metre court. Right attacking clips reflect along the long axis.
    """
    if (
        units not in ("ft", "m")
        or attack not in ("left", "right")
        or origin not in ("center", "corner")
    ):
        raise ValueError("Use ft or m, left or right, and center or corner")
    if (
        set(roles) != set(ROLES)
        or len(set(roles.values())) != 10
        or any(not isinstance(v, str) or not v.strip() for v in roles.values())
    ):
        raise ValueError("Map HSABChsabc to ten different string IDs")
    lookup = {v: k for k, v in roles.items()}
    scale = 1 / 0.3048 if units == "m" else 1.0
    frames = []
    start = period = first_time = None
    for row in records:
        j = index(row["frame_id"])
        time = _seconds(row["timestamp"])
        if start is None:
            start, period, first_time = j, row["period_id"], time
        i = j - start
        if (
            period is None
            or row["period_id"] != period
            or i not in (len(frames), len(frames) - 1)
            or i < 0
        ):
            raise ValueError("Expected one period and consecutive ordered frames")
        if not isfinite(time) or abs(time - first_time - i / 25) > 0.002000001:
            raise ValueError("Expected 25 Hz elapsed time within 2 ms")
        if i == len(frames):
            if frames and len(frames[-1]) != 10:
                raise ValueError("Missing player")
            frames.append({})
        role = lookup.get(str(row["player_id"]))
        if role is None or role in frames[-1]:
            raise ValueError("Unknown or duplicate player")
        x, y = float(row["x"]) * scale, float(row["y"]) * scale
        if origin == "corner":
            x -= 14 / 0.3048
            y -= 7.5 / 0.3048
        frames[-1][role] = [x if attack == "left" else -x, y]
    if not frames or len(frames[-1]) != 10:
        raise ValueError("Missing frame or player")
    passes = None if pass_frame is None else [index(pass_frame) - start]
    return Screen(id=clip_id, frames=frames, pass_frames=passes)


def from_kloppy(dataset: Any, **kwargs: Any) -> Screen:
    """Read a sliced Kloppy TrackingDataset without requiring Kloppy at import time."""
    if dataset.frame_rate != 25:
        raise ValueError("Kloppy data must be sampled at 25 Hz")

    def records():
        for f in dataset.frames:
            if len(f.players_data) != 10:
                raise ValueError("Expected ten tracked basketball players")
            for player, tracked in f.players_data.items():
                point = tracked.coordinates
                if point is None:
                    raise ValueError("Missing Kloppy coordinates")
                yield dict(
                    frame_id=f.frame_id,
                    period_id=f.period.id,
                    timestamp=f.timestamp,
                    player_id=player.player_id,
                    x=point.x,
                    y=point.y,
                )

    return from_records(records(), **kwargs)
