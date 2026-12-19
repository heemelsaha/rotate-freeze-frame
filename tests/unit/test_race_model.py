"""Analytic and synthetic checks of BR1 without tracking inputs."""

import json
from pathlib import Path

import numpy as np
import pytest

from rotate.screens.film import Screen


@pytest.fixture
def study(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "scripts"))
    import race_study

    return race_study


def test_tied_events_and_censor(study):
    m = study.m
    rows = [
        dict(t=t, event=k)
        for t, k in [(0, "censor"), (3, "expiry"), (3, "different"), (3, "censor"), (30, "other")]
    ]
    table = m.first_table(rows)
    assert table[2].tolist() == [2, 1, 0, 1, 0, 0]
    assert m.endpoint(rows[3], 3) == 0 and m.endpoint(rows[3], 4) == -1
    assert np.allclose(m.aj(table)[3], [0.5, 0.25, 0, 0.25, 0, 0])
    with pytest.raises(ValueError):
        m.first_table([dict(t=2, event="expiry")])


def test_grid_matches_exact_beta(study):
    m = study.m
    # One Bernoulli trial per game reduces to the ordinary conjugate beta.
    panel = m.grid([1, 0, 1], [1, 1, 1], (1, 1, (5, 20)), size=512)
    assert np.isclose(1 - m.moments(panel, 1)[0], 0.6, atol=1e-6)
    with pytest.raises(ValueError):
        m.grid([2], [1])


def test_recover_synthetic_rates(study):
    m = study.m
    rng = np.random.default_rng(702)
    n = np.full(60, 180)
    y = rng.binomial(n, rng.beta(10, 240, len(n)))
    panel = m.grid(y, n)
    assert abs(1 - m.moments(panel, 1)[0] - 0.04) < 0.01
    assert abs(np.mean((1 - m.draws(panel, rng, 50000)) ** 5) - m.moments(panel, 5)[-1]) < 0.004


def test_curve_mass(study):
    m = study.m
    tab = np.zeros((3, 25, 6), int)
    tab[:, :, 0] = 10
    tab[:, 4, 1] = 2
    p = m.curve(tab)
    assert np.allclose(p.sum(axis=1), 1)
    assert (p[:2, 1] == 0).all()
    assert (np.diff(p[:, 0]) <= 0).all()
    sample = m.curve(tab, num=6000, rng=np.random.default_rng(4))
    assert np.max(abs(sample.mean(axis=0) - p)) < 0.015


def test_replacement_tree_keeps_unknowns_out(study):
    m = study.m
    states = ["unknown", "persist", "early_loss", "multiple", "empty", "other", "better"]
    c = m.branch_counts([dict(state=k) for k in states])
    assert c.tolist() == [0, 0, 2, 1, 1]
    v = m.branches(c[None, :])
    assert np.isclose(v[:4].sum(), 1) and np.isclose(v[4], v[3] * v[5])
    assert np.isclose(v[5], 0.5)
    assert np.isclose(m.branches(np.zeros((7, 5), int))[5], 0.5)


def test_no_unseen_feature_scaling(study):
    m = study.m
    x = np.arange(24).reshape(-1, 2)
    y = np.arange(12) % 4
    assert np.allclose(m.ridge(x, y, x[:1]), m.ridge(x, y, np.vstack((x[:1], 10000 * x[-1:])))[0])
    with pytest.raises(ValueError):
        m.loss(np.full((1, 4), 0.25), np.array([-1]))


def test_first_opening_is_causal(study):
    d = study.check()
    a = json.loads((study.ROOT / "docs/study_b/pass-demo.json").read_text())[0]
    pred = study.forecast(Screen.model_validate(a), d)
    a["frames"] = a["frames"][: pred["frame"] + 1]
    assert pred == study.forecast(Screen.model_validate(a), d)
    assert abs(sum(pred["ridge_600ms"].values()) - 1) < 1e-7


def test_first_event_integrity(study):
    d = study.check()
    assert sum(r["metrics"]["15"]["ridge"]["n"] for r in d["folds"].values()) == 664
    d["groups"]["long"]["risk"][0][0] += 1
    with pytest.raises(ValueError):
        study.verify(d)
