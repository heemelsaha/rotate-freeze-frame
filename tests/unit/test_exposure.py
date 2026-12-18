import json
from pathlib import Path

import pytest

from rotate import ExposureAudit
from rotate.screens.exposure import gap, sensitivity

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def rows():
    return json.loads((ROOT / "docs/study_b/help-demo.json").read_text())


def test_original_pair_and_nearest_are_distinct(rows):
    late, early, stay_open, stay = map(ExposureAudit().measure, rows)
    assert late["pair_ft"] == early["pair_ft"]
    assert late["growth_ft"] == pytest.approx(136**0.5 - 4)
    assert early["growth_ft"] == pytest.approx(20**0.5 - 4)
    assert early["nearest"] == "b" and early["closer_teammate"]
    assert late["closure_s"] == late["above_s"] == 0.56
    assert stay_open["closure_s"] is None and stay_open["end_flag"]
    assert stay["status"] == "below"
    a = ExposureAudit().evaluate(rows)
    assert (a["selected"], a["flagged"], a["closed"], a["other_total"]) == (3, 2, 1, 6)
    assert len(sensitivity(rows)) == 11


def test_inclusive_boundary_and_censoring(rows):
    r = rows[2]
    for f in r["frames"][26:]:
        f["c"] = [-39, -15]
    for f in r["frames"][49:]:
        f["c"] = [-39, -16]
    a = ExposureAudit().measure(r)
    assert a["closure_s"] is None and not a["end_flag"]
    r["frames"][48]["c"] = [-39, -16]
    assert ExposureAudit().measure(r)["closure_s"] == 23 / 25


def test_future_does_not_choose_helper(rows):
    r = rows[0]
    before = ExposureAudit().measure(r)
    for f in r["frames"][26:]:
        f["a"] = f["H"]
    after = ExposureAudit().measure(r)
    for k in ("helper", "growth_ft", "status", "other_flags"):
        assert before[k] == after[k]


def test_ties_and_absent_estimates(rows):
    r = rows[0]
    for f in r["frames"]:
        f["b"] = f["c"]
    assert ExposureAudit().measure(r)["status"] == "tie"
    assert ExposureAudit().evaluate([r])["mean_above_s"] is None
    assert gap(r["frames"][0], "C")[1] == "bc"


@pytest.mark.parametrize("bad", [0, -1, False, float("nan"), float("inf")])
def test_settings(bad):
    with pytest.raises(ValueError):
        ExposureAudit(growth_ft=bad)


def test_review_rejects_invalid_data(rows):
    audit = ExposureAudit()
    with pytest.raises(ValueError):
        audit.review(rows * 2)
    with pytest.raises(ValueError):
        audit.review([])
    rows[0]["frames"].pop()
    with pytest.raises(ValueError):
        audit.review(rows)


def test_public_demo(rows, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    from exposure_demo import examples

    assert rows == examples()
    page = ExposureAudit().review(rows, illustrative=True)
    assert (ROOT / "docs/help.html").read_text() == page
    assert '"illustrative": true' in page
