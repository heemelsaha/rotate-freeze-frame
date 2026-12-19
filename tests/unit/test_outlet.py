"""LO1 invariants, known trajectories, and a held-out outcome leakage check."""

import json
from pathlib import Path

import numpy as np
import pytest

from rotate.screens.film import Screen
from rotate.screens.outlet import inspect, snapshot, trace
from rotate.screens.unthrown import paths

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def study(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import outlet_study

    return outlet_study


def test_same_frame_and_intermittent():
    ok = np.zeros((20, 4), bool)
    ok[:4, 0] = True
    ok[4:9, 1] = True
    ws, _ = paths(ok)
    first = dict(start=7, role="S")
    assert trace(ws, first, 23)["at_expiry"] == ["A"]
    assert trace(ws, first, 23)["at_horizon"] == []
    ok[4, 1] = False
    ws, _ = paths(ok)
    assert trace(ws, first, 23)["state"] == "lost"
    assert trace(ws, first, 11)["state"] == "stopped"
    assert trace(ws, first, 12)["at_horizon"] is None
    assert trace(ws, first, 12)["state"] == "lost"


def test_tie_prefix_and_boundary():
    ws = [dict(start=7, role=k, end=None) for k in "BAS"]
    e = {k: np.ones((10, 4)) for k in ("gap", "margin", "score", "pressure", "flight")}
    first = snapshot(ws, e)
    assert first["role"] == "S" and first["backups"] == ["A", "B"]
    assert trace(ws, first, 22)["state"] == "stopped"
    assert trace(ws, first, 23)["state"] == "active"
    e["margin"][3:, 0] = 100
    ws.append(dict(start=8, role="C", end=10))
    assert first == snapshot(ws, e)
    with pytest.raises(ValueError):
        trace(ws, first, 7)
    with pytest.raises(ValueError):
        snapshot([], e)


def test_public_examples():
    data = json.loads((ROOT / "docs/study_b/pass-demo.json").read_text())
    relay, late, stay, cutoff = [inspect(Screen.model_validate(c)) for c in data]
    assert relay["state"] == "lost" and relay["at_horizon"] == ["B"]
    assert late["at_horizon"] == stay["at_horizon"] == []
    assert cutoff["backups"] == ["A"] and cutoff["state"] == "active"
    assert inspect(Screen.model_validate(dict(data[0], pass_frames=[15])))["state"] == "stopped"
    assert (
        inspect(Screen.model_validate(dict(data[0], pass_frames=[4])))["state"]
        == "insufficient_history"
    )


def test_report_drift(study):
    d = study.check()
    d["games"]["114086"]["lost"] += 1
    with pytest.raises(ValueError, match="Partition"):
        study.verify(d)


def test_game_held_out(study):
    rng = np.random.default_rng(3)
    rows = [dict(game=i // 20, x=rng.normal(size=7), y=i % 4, points=i % 3) for i in range(80)]
    before = study.fold(rows, 0)
    for r in rows[:20]:
        r["y"] = 0
        r["points"] = 7
    after = study.fold(rows, 0)
    for name in study.MODELS:
        assert before[name]["expected"] == after[name]["expected"]
        assert before[name]["actual"] != after[name]["actual"]


def test_failed_checks_and_assumptions():
    data = json.loads((ROOT / "docs/study_b/pass-demo.json").read_text())
    clip = Screen.model_validate(data[0])
    row = inspect(clip)
    assert len(row["variants"]) == 4
    assert [f["frame"] for f in row["failed_checks"]] == [13, 14, 15]
    assert all(f["checks"] for f in row["failed_checks"])
    with pytest.raises(ValueError):
        inspect(clip, 0)
    cut = Screen.model_validate(dict(data[0], pass_frames=[12]))
    after = Screen.model_validate(
        dict(data[0], pass_frames=[12], frames=data[0]["frames"][:12] + [data[1]["frames"][0]] * 20)
    )
    assert inspect(cut) == inspect(after)
