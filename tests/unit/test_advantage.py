"""AW1 mechanism, eligibility and evidence checks using synthetic and aggregate data."""

import json
from copy import deepcopy
from pathlib import Path

import pytest

from rotate.screens.advantage import AdvantageWindow

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def rows():
    return json.loads((ROOT / "docs/study_b/window-demo.json").read_text())


@pytest.fixture
def study(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import advantage_study

    return advantage_study


def test_wider_can_expire(rows):
    m = AdvantageWindow()
    history = rows[0]["frames"][20:26]
    a, b, c = [m.estimate(history, k) for k in "ABC"]
    assert a["gap"] == 12 and b["gap"] == 8
    assert a["pressure"] == pytest.approx(0.6)
    assert a["margin"] < 0 < b["margin"]
    assert b["pressure"] == pytest.approx(1.6)
    assert not c["open"] and not c["fits"]
    assert m.observe(a, rows[0]["frames"][26:])["crossing"] == pytest.approx(0.6)


def test_future_cannot_change_estimate(rows):
    m = AdvantageWindow()
    original, brake = rows[0]["frames"], rows[2]["frames"]
    pred = m.estimate(original[20:26], "A")
    assert pred == m.estimate(brake[20:26], "A")
    assert m.observe(pred, original[26:])["result"] == "closed"
    assert m.observe(pred, brake[26:])["result"] == "lasted"
    assert m.observe(pred, brake[26 : 25 + pred["frames"]])["result"] == "unknown"
    assert m.observe(pred, brake[26 : 26 + pred["frames"]])["result"] == "lasted"


def test_threshold_and_other_defenders(rows):
    m = AdvantageWindow()
    f = rows[0]["frames"][25]
    pred = m.estimate([f] * 6, "A")
    assert pred["bounded"] and pred["pressure"] == 2
    f["s"] = [-39, 15]
    assert not m.estimate([f] * 6, "A")["open"]
    assert m.observe(pred, [f])["result"] == "closed"
    with pytest.raises(ValueError):
        m.estimate([f] * 7, "A")
    with pytest.raises(ValueError):
        AdvantageWindow(speed=1).estimate([f] * 6, "A")


@pytest.mark.parametrize("v", [0, -1, True, float("nan"), float("inf")])
def test_bad_physics(v):
    with pytest.raises(ValueError):
        AdvantageWindow(preparation=v)


def test_offline_review(rows):
    m = AdvantageWindow()
    assert m.review(rows, illustrative=True) == (ROOT / "docs/window.html").read_text()
    with pytest.raises(ValueError):
        m.review(rows + rows)
    with pytest.raises(ValueError):
        m.review([dict(rows[0], pass_frames=[25])])


def test_eligibility(study, rows):
    frames = {i: (1, i * 40, f) for i, f in enumerate(rows[0]["frames"])}
    pick = dict(chanceId="x", frame=0, ballhandlerId="H", screenerId="S")
    chance = dict(
        id="x", endFrame=75, offPlayerIds=list("HSABC"), defPlayerIds=list("hsabc"), ptsScored=0
    )
    events = dict(
        picks=[pick],
        touches=[dict(chanceId="x", startFrame=0, endFrame=45, playerId="H")],
        chances=[chance],
        passes=[],
    )

    def collect():
        return list(study.decisions(events, frames, {}, study.Counter()))

    assert len(collect()) == 1
    events["passes"] = [dict(chanceId="x", startFrame=24, endFrame=None)]
    assert not collect()
    events["passes"] = []
    events["picks"].append(dict(pick, frame=25))
    assert not collect()
    events["picks"].pop()
    del frames[27]
    assert len(collect()[0][0]) == 7
    del frames[24]
    assert not collect()


def test_split_and_ledger(study, tmp_path):
    with pytest.raises(PermissionError):
        study.read_game(tmp_path, "unlisted")
    actual = study.audit()
    assert actual["counts"]["plays"] == 599
    assert actual["settings"]["base"]["known"] == 1253
    assert actual["by_game"]["188630"]["accuracy"] < actual["by_game"]["188630"]["always_open"]
    raw = json.loads(study.REPORT.read_text())
    invalid = deepcopy(raw)
    invalid["games"]["114086"]["settings"]["base"]["short"] += 1
    with pytest.raises(ValueError):
        study.verify(invalid)
    del raw["games"]["188630"]
    with pytest.raises(ValueError):
        study.verify(raw)
