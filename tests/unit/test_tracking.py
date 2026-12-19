import json
from collections import namedtuple
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace as Obj

import pytest
from second_look import analyze
from second_look.tracking import from_kloppy, from_records

CLIP = json.loads(
    (Path(__file__).resolve().parents[2] / "docs/study_b/pass-demo.json").read_text()
)[0]
ROLES = {k: str(i) for i, k in enumerate("HSABChsabc")}
KW = dict(roles=ROLES, units="ft", attack="left", clip_id="test")


def records():
    return [
        dict(frame_id=i + 100, player_id=ROLES[k], period_id=1, timestamp=i / 25, x=x, y=y)
        for i, f in enumerate(CLIP["frames"])
        for k, (x, y) in f.items()
    ]


def test_records():
    assert from_records(records(), **KW).frames == CLIP["frames"]
    rows = records()
    for row in rows:
        row.update(x=14 - row["x"] * 0.3048, y=7.5 + row["y"] * 0.3048)
    clip = from_records(
        rows, **dict(KW, units="m", origin="corner", attack="right"), pass_frame=110
    )
    assert clip.pass_frames == [10]
    assert clip.frames[0]["A"] == pytest.approx(CLIP["frames"][0]["A"])
    assert analyze(clip).next_interruption()["state"] == "stopped_before_forecast"


@pytest.mark.parametrize(
    "field,value",
    [
        ("period_id", 2),
        ("timestamp", 0.2),
        ("frame_id", 105),
        ("player_id", "unknown"),
        ("x", float("nan")),
    ],
)
def test_broken_frame(field, value):
    rows = records()
    rows[10][field] = value
    with pytest.raises(ValueError):
        from_records(rows, **KW)


def dataset():
    player = namedtuple("Player", ["player_id"])
    frames = [
        Obj(
            frame_id=i,
            period=Obj(id=1),
            timestamp=timedelta(seconds=i / 25),
            players_data={
                player(ROLES[k]): Obj(coordinates=Obj(x=x, y=y)) for k, (x, y) in f.items()
            },
        )
        for i, f in enumerate(CLIP["frames"])
    ]
    return Obj(frames=frames, frame_rate=25)


def test_kloppy_contract():
    ds = dataset()
    assert from_kloppy(ds, **KW).frames == CLIP["frames"]
    ds.frame_rate = 10
    with pytest.raises(ValueError):
        from_kloppy(ds, **KW)
    ds.frame_rate = 25
    ds.frames[0].players_data.clear()
    with pytest.raises(ValueError):
        from_kloppy(ds, **KW)
