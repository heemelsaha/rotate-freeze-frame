"""AC1 synthetic geometry, temporal boundaries and aggregate accounting."""

import json
from pathlib import Path

import pytest

from rotate.screens.chains import Rule, analyze, clearance, episodes, link, motion, signals
from rotate.screens.film import Screen

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def study(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import chain_study

    return chain_study


@pytest.fixture
def clips():
    return [
        Screen.model_validate(c)
        for c in json.loads((ROOT / "docs/study_b/chain-demo.json").read_text())
    ]


def test_demo(clips):
    result = [analyze(c) for c in clips]
    assert [r["chains"] for r in result] == [[[0, 1, 2]], [[0], [1, 2]], [[0]]]
    page = (ROOT / "docs/chains.html").read_text()
    assert json.loads(page.split("const data=")[1].split(";")[0]) == dict(
        illustrative=True, clips=result
    )


def test_prefix(clips):
    c = clips[0]
    full = analyze(c)
    for stop in [8, 15, 16, 18, 19, 40, 44]:
        cut = analyze(c.model_copy(update={"pass_frames": [stop]}))
        assert len(cut["frames"]) == stop
        assert cut["signals"] == full["signals"][: stop - 5]
        assert cut["windows"] == [
            dict(w, end=w["end"] if w["end"] and w["end"] < stop else None)
            for w in full["windows"]
            if w["start"] < stop
        ]
    with pytest.raises(ValueError):
        analyze(c.model_copy(update={"pass_frames": [7]}))


def test_confirmation():
    def row(gap):
        return {k: dict(gap=gap if k == "S" else 6, fits=True, lane=3) for k in "SABC"}

    ws = episodes([row(x) for x in [6, 6, 6, 7, 7, 6, 7, 7, 7, 6, 6, 7, 6, 6, 6]], Rule())
    assert ws == [dict(role="S", start=13, end=19, fresh=True)]


def test_lane(clips):
    f = clips[0].frames[0] | {"H": [-10, 0], "B": [-20, 0], "h": [-9, 0]}
    assert clearance(f, "B") == 1
    assert clearance(f, "B", 3) == 4
    assert clearance(f | {"h": [-15, 0]}, "B") == 0
    assert clearance(f | {"h": [-21, 0]}, "B") == 1


def test_motion(clips):
    a = clips[0].frames[0]
    b = a | {"A": [-37, 20], "a": [-37, 14]}
    assert motion(a, b, "A") == (-1, -4)
    assert motion(b, a, "A") == (1, 4)


@pytest.mark.parametrize(
    ("start", "role", "fresh", "links"),
    [
        (10, "B", True, False),
        (11, "B", True, True),
        (20, "B", True, True),
        (21, "B", True, False),
        (15, "A", True, False),
        (15, "B", False, False),
    ],
)
def test_edges(start, role, fresh, links):
    ws = [
        dict(role="A", end=10, start=7, fresh=False),
        dict(role=role, start=start, end=None, fresh=fresh),
    ]
    assert (len(link(ws, 10)) == 1) == links


def test_disjoint():
    ws = [
        dict(role=k, start=i, end=j, fresh=True)
        for k, i, j in [("A", 7, 14), ("B", 8, 16), ("C", 18, None), ("S", 19, None)]
    ]
    assert link(ws, 10) == [[0, 3], [1, 2]]


def test_control_boundaries(study, clips):
    ws = analyze(clips[0])["windows"]
    assert study.controls([(ws, 25)], 10, 5)["eligible"] == 0
    r = study.controls([(ws, 26)], 10, 5)
    assert (r["eligible"], r["observed"], r["matched"]) == (1, 1, 0)
    assert r == study.controls([(ws, 26)], 10, 5)
    assert not study.hit([15, 26], 15, 10)


def test_aggregate(study):
    d = study.check()
    assert d["totals"]["with_chain"] == 129
    assert d["rules"]["base"]["observed"] == 136
    assert d["rules"]["base"]["eligible"] == 630
    assert d["lengths"] == {"1": 1389, "2": 125, "3": 14, "4": 1}
    rows = json.loads(study.REPORT.read_text())
    rows["114243"]["totals"]["expired"] += 1
    with pytest.raises(ValueError):
        study.summary(rows)


def test_screen_role(clips):
    frames = clips[0].frames[:6]
    switched = [dict(f, A=f["S"], S=f["A"]) for f in frames]
    assert signals(frames)[0]["S"] == signals(switched)[0]["A"]


@pytest.mark.parametrize("gap", [1, 2])
def test_short_interruptions_do_not_restart_active_windows(gap):
    rows = [
        {k: dict(gap=7 if k == "B" and yes else 0) for k in "SABC"}
        for yes in [True] * 3 + [False] * gap + [True] * 3 + [False] * 3
    ]
    assert episodes(rows, Rule(spacing=True)) == [
        dict(role="B", start=7, end=13 + gap, fresh=False)
    ]
