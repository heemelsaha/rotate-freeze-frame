"""WT1 boundary, selection and blinding checks using invented clips only."""

import json
from copy import deepcopy
from pathlib import Path

import numpy as np
import pytest

from rotate.screens.decision import Screen, affected, example, order, positions, write_page

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def study(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import wait_study

    return wait_study


@pytest.fixture
def demos():
    return [
        Screen.model_validate(a)
        for a in json.loads((ROOT / "docs/study_b/pass-demo.json").read_text())
    ]


def window(role, start, end=None):
    return dict(role=role, start=start, end=end, fresh=True)


@pytest.mark.parametrize(
    ("windows", "length", "state"),
    [
        ([], 50, "none"),
        ([window("A", 7)], 22, "unknown"),
        ([window("A", 7, 18)], 21, "early_loss"),
        ([window("A", 7, 23)], 31, "persist"),
        ([window("A", 7, 22)], 23, "empty"),
        ([window("A", 7, 15), window("A", 20)], 23, "reopen"),
        ([window("A", 7, 15), window("B", 15)], 23, "existing"),
        ([window("A", 7, 15), window("B", 7, 20)], 23, "multiple"),
        ([window("A", 7, 15), window("B", 16)], 23, "other"),
    ],
)
def test_horizon(study, windows, length, state):
    e = {k: np.ones((30, 4)) for k in ["gap", "margin", "score"]}
    assert study.wait(windows, e, length, 15)["state"] == state


def test_lane_cannot_be_traded_for_margin(study):
    e = {k: np.ones((30, 4)) for k in ["gap", "margin", "score"]}
    ws = [window("S", 7, 10), window("A", 13)]
    e["margin"][17, 1] = 1.2
    assert study.wait(ws, e, 23, 15)["state"] == "better"
    e["score"][17, 1] = 0.99
    assert study.wait(ws, e, 23, 15)["state"] == "other"


def test_ties_and_duration(study):
    e = {k: np.ones((30, 4)) for k in ["gap", "margin", "score"]}
    ws = [window("S", 7, 11), window("A", 7)]
    assert study.wait(ws, e, 23, 15)["state"] == "existing"
    e["margin"][2, 1] = 2
    assert study.wait(ws, e, 23, 15)["state"] == "persist"
    assert study.duration([dict(ws=ws, e=e, x=range(23))]) == [15, 25]


def test_prefix_only(study, demos):
    x = positions(demos[0].frames)
    with pytest.raises(ValueError):
        study.scores(x, np.ones((26, 10)), "00")
    y = x[:26]
    err = np.zeros((26, 10))
    s = study.scores(y, err, "00")
    assert s["stable"] == s["chain"]
    err[:, 1] = np.nan
    assert study.scores(y, err, "00") is None
    assert affected(x, 15, 1) == affected(x[:16], 15, 1)
    with pytest.raises(ValueError):
        affected(x, 4, 1)


def test_blind_payload(tmp_path, demos):
    a = example(demos[0], 25, "S")
    p = tmp_path / "test.html"
    write_page(p, [a], "blind", "abc")
    payload = json.loads(p.read_text().split("const data=")[1].split(";\n")[0])
    assert payload["clips"] == [dict(id="P001", pause=25, frames=a["frames"][:26])]
    with pytest.raises(FileExistsError):
        write_page(p, [a], "demo")
    with pytest.raises(ValueError):
        example(demos[0], 25, "h")


def test_review_pair(study):
    from review_wait import agreement, compare

    key = dict(
        packet="abc",
        predicted={"P001": ["A"], "P002": []},
        queues={"P001": ["close"], "P002": ["lane"]},
    )
    a = dict(
        packet="abc",
        answers={
            i: dict(action="Hold", useful="Yes", open=dict.fromkeys("SABC", "No"))
            for i in key["queues"]
        },
    )
    b = deepcopy(a)
    b["answers"]["P002"]["useful"] = "Unsure"
    a["answers"]["P001"]["open"]["A"] = "Yes"
    b["answers"]["P001"]["open"]["A"] = "Yes"
    b["answers"]["P001"]["open"]["B"] = "Unsure"
    b["answers"]["P002"]["open"]["C"] = "Yes"
    result = compare(key, a, b)
    assert result["model_vs_consensus"] == {
        "open_flagged": 1,
        "disagree": 1,
        "uncertain": 1,
        "closed_unflagged": 5,
    }
    assert result["close"]["both"] == 1 and result["lane"]["both"] == 0
    assert result["useful"]["raw"] == 0.5 and result["action"]["kappa"] is None
    assert agreement(["A", "B"], ["B", "A"])["kappa"] == -1
    b["packet"] = "different"
    with pytest.raises(ValueError):
        compare(key, a, b)
    b["packet"] = "abc"
    b["answers"].pop("P001")
    with pytest.raises(ValueError):
        compare(key, a, b)


def test_live_order(demos):
    clips = [example(c, 25) for c in demos]
    for method in ("pressure", "close"):
        baseline = order(clips, 2, method)
        changed = deepcopy(clips)
        for r in changed:
            r["signals"] = r["signals"][:21]
        assert [r["id"] for r in order(changed, 2, method)] == [r["id"] for r in baseline]
    with pytest.raises(ValueError):
        order(clips, 0)


def test_reconcile(study):
    d = study.check()
    d["horizons"]["15"]["states"]["persist"] += 1
    with pytest.raises(ValueError):
        study.verify(d)
