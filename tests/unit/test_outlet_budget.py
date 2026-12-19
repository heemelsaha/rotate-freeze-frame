"""The film selection methods must target the same observed losses."""

import json
from pathlib import Path

import numpy as np
import pytest


def test_reference_and_rank_order(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "scripts"))
    import outlet_budget as budget

    saved = json.loads(budget.REPORT.read_text())
    budget.verify(saved)
    saved["totals"]["10"]["pressure"] += 1
    with pytest.raises(ValueError, match="sum"):
        budget.verify(saved)
    rng = np.random.default_rng(17)
    rows = [dict(game=1, x=rng.normal(size=7), y=i % 4) for i in range(60)]
    for i in range(20):
        rows.append(dict(game=2, x=[1, 1, i, 1, 1, int(i < 10), 1], y=int(i >= 10)))
    scores = budget.score(rows, 2)
    assert scores["10"]["pressure"] == 10
    assert scores["10"]["count_then_pressure"] == 0
    assert scores["10"]["random_expectation"] == 5
    with pytest.raises(ValueError, match="candidates"):
        budget.score(rows[:-1], 2)
