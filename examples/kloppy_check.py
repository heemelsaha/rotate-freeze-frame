"""Run with Kloppy installed. No external matches or tracking files."""

import json
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

from kloppy.domain import Frame, Player, PlayerData, Point
from second_look.tracking import from_kloppy

clip = json.loads(
    (Path(__file__).resolve().parents[1] / "docs/study_b/pass-demo.json").read_text()
)[0]
players = {k: Player(player_id=k, team=None, jersey_no=j) for j, k in enumerate("HSABChsabc", 1)}
frames = [
    Frame(
        period=SimpleNamespace(id=1),
        timestamp=timedelta(milliseconds=40 * i),
        statistics=[],
        ball_owning_team=None,
        ball_state=None,
        frame_id=i,
        players_data={
            players[k]: PlayerData(coordinates=Point(x=x, y=y)) for k, (x, y) in f.items()
        },
        other_data={},
        ball_coordinates=None,
    )
    for i, f in enumerate(clip["frames"])
]
ds = SimpleNamespace(frame_rate=25, frames=frames)
assert (
    from_kloppy(
        ds, clip_id="Relay", attack="left", units="ft", roles={k: k for k in players}
    ).frames
    == clip["frames"]
)
print("Kloppy domain round trip passed")
