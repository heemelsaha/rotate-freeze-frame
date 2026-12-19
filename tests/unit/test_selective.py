"""Regression checks for selective calls and nested whole-game evaluation."""

import json
from pathlib import Path

import numpy as np
import pytest

import rotate
from rotate.screens import stability
from rotate.screens.unthrown import estimate, mask, positions

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def study(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import selective_study

    return selective_study


@pytest.fixture
def clip():
    return rotate.analyze(json.loads((ROOT / "docs/study_b/pass-demo.json").read_text())[0])


def test_exact_and_missing(clip):
    errors = np.zeros((len(clip.clip.frames), 10))
    result = clip.interruption_stability(errors)
    assert result["call"] == "interrupted"
    assert result["simulated_interruption"] == {"drift": 1, "offset": 1}
    errors[:, 3] = np.nan
    assert clip.interruption_stability(errors)["call"] == "unsupported"
    with pytest.raises(ValueError):
        clip.interruption_stability(errors[:, :9])


def test_cutoff_and_prefix(clip):
    e = np.ones((len(clip.clip.frames), 10))
    a = clip.interruption_stability(e)
    e[23:] = 1e4
    assert clip.interruption_stability(e) == a
    short = rotate.analyze(clip.clip.model_copy(update={"pass_frames": [22]}))
    assert short.interruption_stability(e)["call"] == "unsupported"
    x = positions(clip.clip.frames)
    f = stability.prefix_features(x, 12)
    x[13:] = 0
    assert f == stability.prefix_features(x, 12)
    assert len(f["current"]) == 3 and len(f["history"]) == 4


@pytest.mark.parametrize("matches,expected", [(44, "review"), (45, "continuous")])
def test_both_noise_models_required(monkeypatch, matches, expected):
    def fake(x, errors, start, rho, seed):
        return np.zeros(50), np.arange(50) >= (matches if rho < 1 else 50)

    monkeypatch.setattr(stability, "replay", fake)
    r = stability.screen(np.zeros((23, 10, 2)), np.ones((23, 10)), 7, False, 42)
    assert r["call"] == expected
    assert r["simulated_interruption"]["drift"] == (50 - matches) / 50


def test_replay_equivalence(clip, study):
    x = positions(clip.clip.frames[:23])
    err = np.ones((23, 10))
    for rho in (1, 0.98):
        a, b = stability.replay(x, err, 7, rho, 23)
        sims = study.or1.noise(x, err, 50, rho, np.random.default_rng(23))
        c, d = study.or1.interruptions(mask(estimate(sims)), 7)
        assert np.array_equal(a, c) and np.array_equal(b, d)


def test_selection_and_leakage(study):
    assert study.choose(np.ones((6, 13))) == 0
    assert study.choose(np.tile([1, 0, 1], (6, 1))) == 1
    with pytest.raises(ValueError, match="leakage"):
        study.predictions(
            [dict(g="A")] * 2,
            np.ones(2),
            np.array([True, False]),
            np.array([False, True]),
            False,
            False,
        )


def test_saved(study):
    d = study.check()
    d["models"]["points"]["average"] += 1
    with pytest.raises(ValueError):
        study.verify(d)


def test_outer_target_isolation(study):
    rows = [
        (g, i % 2 == 0, [float(i), 1, 2, 3, 4, 5, 6], False) for g in study.GAMES for i in range(12)
    ]
    a = study.event_scores(rows)
    other = [(g, not y if g == study.GAMES[0] else y, x, s) for g, y, x, s in rows]
    b = study.event_scores(other)
    for k, fold in a["folds"].items():
        assert fold[study.GAMES[0]]["hits"] + b["folds"][k][study.GAMES[0]]["hits"] == 10


def test_missing_class_counts(study):
    d = study.check()
    d["next_event"]["resolved"]["n"] += 1
    with pytest.raises(ValueError, match="Censoring"):
        study.verify(d)


def test_held_out_outcomes_cannot_change_predictions(study):
    rows = []
    for g in ("A", "B", "C"):
        for i in range(6):
            rows.append(
                dict(
                    g=g,
                    ctx=dict(off=g, opp="away", period="1", start="live", clock=i, shot=i, score=0),
                    current=[i],
                    history=[i % 2],
                )
            )
    train = np.array([r["g"] != "C" for r in rows])
    y = np.arange(len(rows), dtype=float) % 2
    before = study.predictions(rows, y, train, ~train, True, True)
    y[~train] = 1 - y[~train]
    assert np.array_equal(before, study.predictions(rows, y, train, ~train, True, True))
    assert np.all(before[0] == 0.5)
