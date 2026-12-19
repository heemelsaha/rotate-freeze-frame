"""Known access timelines, input boundaries and independent detector checks."""

import json
from pathlib import Path

import numpy as np
import pytest

from rotate.screens.film import Screen
from rotate.screens.resilience import analyze, movement, recovery, timeline
from rotate.screens.unthrown import paths

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def study(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import resilience_study

    return resilience_study


def w(role, start, end=None):
    return dict(role=role, start=start, end=end)


def test_preserve_vs_regenerate():
    ws = [w("A", 7, 10), w("B", 10)]
    assert timeline(ws, 7, 23)["state"] == "continuous"
    ws[1]["start"] = 13
    v = timeline(ws, 7, 23)
    assert v["state"] == "restored" and v["empty_seconds"] == 0.12
    assert recovery(ws, "A", 10, 23, 3) == dict(state="different", seconds=0.12, roles=["B"])
    assert recovery(ws, "A", 10, 13, 3)["state"] == "stopped"
    assert recovery(ws, "A", 10, 13, 2)["state"] == "absent"


def test_multiple_interruptions_and_same_frame_returns():
    ws = [w("A", 7, 11), w("B", 13, 16), w("A", 13, 17), w("S", 20)]
    r = timeline(ws, 7, 23)
    assert r["longest_seconds"] == 0.12 and r["empty_seconds"] == 0.2
    assert r["multiple_seconds"] == 0.12
    assert recovery(ws, "A", 11, 23)["state"] == "both"
    assert recovery(ws, "S", 17, 23)["state"] == "same"
    assert timeline(ws, 7, 12)["state"] == "incomplete"
    with pytest.raises(ValueError):
        recovery(ws, "B", 13, 23)


def test_right_endpoint():
    r = timeline([w("A", 7, 22)], 7, 23)
    assert r["state"] == "empty" and r["empty_seconds"] == 0
    assert timeline([w("A", 7, 22)], 7, 22)["first_empty"] is None
    with pytest.raises(ValueError):
        timeline([], 7, 23)


def test_mc_state_machine_agrees(study):
    rng = np.random.default_rng(11)
    for start in (7, 8, 9, 10):
        ok = rng.random((64, 21, 4)) > 0.5
        ok[:, start - 7 : start - 4, 0] = True
        seconds, flags = study.interruptions(ok, start)
        for i, signals in enumerate(ok):
            ws, _ = paths(signals)
            v = timeline(ws, start, 26)
            assert seconds[i] == v["empty_seconds"]
            assert bool(flags[i]) == (v["first_empty"] is not None)


def test_relay_and_exclusive_pass():
    clip = Screen.model_validate(json.loads((ROOT / "docs/study_b/pass-demo.json").read_text())[0])
    v = analyze(clip)
    assert v["state"] == "restored" and v["empty_seconds"] == 0.12
    assert v["recovery"]["5"]["state"] == "different"
    stopped = analyze(clip.model_copy(update={"pass_frames": [15]}))
    assert stopped["state"] == "incomplete" and "movement" not in stopped
    assert stopped == analyze(clip.model_copy(update={"frames": clip.frames[:15]}))
    with pytest.raises(ValueError):
        movement(np.zeros((8, 10, 2)), "A", 7)


def test_saved_results(study):
    d = study.check()
    d["returns"]["10"]["absent"] += 1
    with pytest.raises(ValueError):
        study.verify(d)


def test_analysis_surface():
    import rotate

    c = json.loads((ROOT / "docs/study_b/pass-demo.json").read_text())[0]
    result = rotate.analyze(c)
    assert result.forecast()["first"] == result.offensive_resilience()["first"] == 7
    assert result.last_outlet()["state"] == "lost"
    assert result.passing_windows()[0]["end"] == 15
    assert result.movement_checks() == dict(single=["a"], defence=True, attack=False)
    assert rotate.analyze(dict(c, pass_frames=[15])).movement_checks() is None
