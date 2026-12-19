"""AW2 decision-time ranking, outcome handling and reproduction."""

import json
from pathlib import Path

import pytest

from rotate.screens.priority import METHODS, entry, rank, scores, shortlist

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def bench(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import window_benchmark

    return window_benchmark


@pytest.fixture
def demo():
    return json.loads((ROOT / "docs/study_b/window-demo.json").read_text())


def test_entry():
    assert entry([(14 - 0.4 * i, 0) for i in range(6)]) == pytest.approx(0.6)
    assert entry([(14 + i, 0) for i in range(6)]) == 2
    assert entry([(12 - i, 7) for i in range(6)]) == 2
    assert entry([(12 - i, 6) for i in range(6)]) == pytest.approx(0.28)
    assert entry([(6, 0)] * 6) == 0
    with pytest.raises(ValueError):
        entry([(float("nan"), 0)] * 6)


def test_decision_support(demo):
    h = demo[0]["frames"][20:26]
    for invalid in [h[:-1], h + h[:1], h[:-1] + [{}]]:
        with pytest.raises(ValueError):
            scores(invalid)
    h[2]["A"][0] = float("inf")
    with pytest.raises(ValueError):
        scores(h)


@pytest.mark.parametrize("method", METHODS)
def test_replay_is_not_a_feature(demo, method):
    full = shortlist(demo, 3, method)
    for row in demo:
        row["frames"] = row["frames"][:26]
    assert shortlist(demo, 3, method) == full
    pair = shortlist(demo[::2], 2, method)
    assert [p["id"] for p in pair] == ["Race", "Brake"]
    assert pair[0]["score"] == pair[1]["score"]


def test_shortlist(demo):
    assert rank([{}, {"B": {"margin": 0}, "A": {"margin": 0}}]) == [(1, "A")]
    with pytest.raises(ValueError):
        shortlist(demo, 0)
    with pytest.raises(ValueError):
        shortlist(demo * 2, 1)
    demo[0]["pass_frames"] = [25]
    with pytest.raises(ValueError):
        shortlist(demo, 1)


def test_outcomes(bench):
    assert bench.clip({"A": "unknown", "B": "closed"}) == "closed"
    assert bench.clip({"A": "unknown", "B": "lasted"}) == "unknown"
    with pytest.raises(ValueError):
        bench.clip({})
    hit = {k: [6, 0] for k in "hsabc"} | {"A": [0, 0]}
    miss = hit | {"A": [-1, 0]}
    assert bench.sustained("A", [hit] * 2) == "unknown"
    assert bench.sustained("A", [hit] * 3) == "closed"
    assert bench.sustained("A", [miss] * 22 + [hit, miss, hit, hit, hit]) == "lasted"


def test_no_replacements(bench):
    features = [{"A": dict.fromkeys(METHODS, i)} for i in range(2)]
    labels = [{"A": "unknown"}, {"A": "closed"}]
    assert bench.queues(features, labels, 1)["margin"]["plays"] == {"unknown": 1}
    with pytest.raises(ValueError):
        bench.queues(features, labels, 3)


def test_pairing(bench):
    assert bench.interval([0, 2]) == [0, 2]
    assert bench.interval([-2] * 7) == [-2, -2]
    assert bench.auc([(0, "closed"), (0, "lasted"), (-1, "unknown")]) == 0.5
    assert bench.auc([(0, "closed")]) is None


def test_report(bench):
    out = bench.check()
    assert [out["10"][k]["plays"]["closed"] for k in METHODS] == [50, 30, 52, 50, 53]
    assert out["10"]["margin"]["bounds"] == [17, 23]
    assert out["10"]["margin"]["overlap"] == 24
    assert out["sensitivity"]["sustained"]["margin"]["closed"] == 48
    rows = json.loads(bench.REPORT.read_text())
    rows["games"]["188630"]["budgets"]["10"]["gap"]["overlap"] = 11
    with pytest.raises(ValueError, match="pairing"):
        bench.verify(rows)
