import pytest

from rotate.statistics import freeze


def test_common_support_and_anchor_drift(monkeypatch):
    monkeypatch.setattr(freeze, "FEATURES", [])
    row = dict(
        game="g", chance_id="x", pick_id="p", frame=1, next_class="third_two", frames_to_next=60
    )
    later = row | dict(pick_id="q", frame=2, frames_to_next=59)
    edge = row | dict(pick_id="r", chance_id="y", frames_to_next=50)
    rows = [row, later, edge]
    block, flow = freeze.align([rows, rows[::-1], rows], 50)
    assert block == [[later]] * 3
    assert flow == dict(intersection=3, boundary=1, repeated=1, retained=1)
    assert freeze.align([rows, rows, rows], 50, False)[1]["retained"] == 2
    with pytest.raises(ValueError, match="drift"):
        freeze.align([rows, rows, [row | dict(next_class="foul")]], 50)
    with pytest.raises(ValueError, match="Duplicate"):
        freeze.align([rows, rows, rows + [row]], 50)


def test_game_copies_keep_pairs_and_distinct_intercepts():
    parts = [
        {
            "a": [dict(game="a", pick_id=k, t=t) for k in [1, 2]],
            "b": [dict(game="b", pick_id=3, t=t)],
        }
        for t in [25, 38, 50]
    ]
    sample = freeze.paired(parts, ["a", "b", "a"])
    for rows in sample:
        assert [r["game"] for r in rows] == ["a#0", "a#0", "b#1", "a#2", "a#2"]
        assert [r["pick_id"] for r in rows] == [1, 2, 3, 1, 2]


def test_strict_lead_and_unclear_denominator():
    def rows(values):
        return [dict(pick_id=i, HELP=3, RELOC=3 + x) for i, x in enumerate(values)]

    a, b = rows([-2, 1, 2, 0]), rows([2, -2, -1, -2])
    result = freeze.shifts([a, b], 1)
    assert result["share"] == 0.25 and result["unclear"] == 3
    assert freeze.shifts([a, b], 2)["flips"] == 0
    with pytest.raises(ValueError, match="Unpaired"):
        freeze.shifts([a, b[::-1]], 1)


def test_decision_requires_direction_and_support():
    c = {"minimum_complete": 1980, "minimum_consistent_deletions": 8}
    assert freeze.verdict([0, 1], [1] * 10, 2000, c) == "unresolved"
    assert freeze.verdict([0.1, 1], [1] * 7 + [-1] * 3, 2000, c) == "unresolved"
    assert freeze.verdict([0.1, 1], [1] * 8 + [-1] * 2, 1980, c) == "increase"
    assert freeze.verdict([-1, -0.1], [-1] * 10, 1980, c) == "decrease"
    assert freeze.verdict([0.1, 1], [1] * 10, 1979, c) == "indeterminate"
    assert freeze.verdict([0.1, 1], [1] * 9, 2000, c) == "indeterminate"
