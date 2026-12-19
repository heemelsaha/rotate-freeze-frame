"""PT1, synthetic and frozen aggregate evidence only."""

import json
from pathlib import Path

import numpy as np
import pytest

from rotate.screens.unthrown import Screen, estimate, mask, paths, positions, review

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def study(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import pass_study

    return pass_study


@pytest.fixture
def demo():
    return [
        Screen.model_validate(c)
        for c in json.loads((ROOT / "docs/study_b/pass-demo.json").read_text())
    ]


def same(a, b):
    """Match structure and labels exactly, and decimals beyond processor rounding."""
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(map(same, a, b))
    if isinstance(a, float):
        return a == pytest.approx(b, rel=0, abs=1e-9)
    return a == b


def test_interactive(demo):
    data = json.loads(
        (ROOT / "docs/unthrown.html").read_text().split("const data=")[1].split(";")[0]
    )
    fresh = list(map(review, demo))
    assert data["illustrative"] and same(data["clips"], fresh)
    fresh[0]["signals"][15]["A"]["score"] += 1e-6
    assert not same(data["clips"], fresh)
    c = data["clips"][-1]
    assert c["windows"][0]["end"] == 15 and c["fixed"][0]["end"] == 25
    assert c["signals"][15]["A"]["gap"] > 11
    assert c["signals"][15]["A"]["score"] < 0.5


def test_batch_and_history(demo):
    x = positions(demo[0].frames)
    one = estimate(x[:51])
    many = estimate(np.stack([x, x + 1]))
    for k in one:
        np.testing.assert_allclose(many[k][1, :46], one[k], atol=1e-10)
    assert np.all(estimate(x, reach=1)["score"] >= estimate(x, reach=2)["score"])
    c = review(demo[0].model_copy(update={"pass_frames": [15]}))
    assert len(c["frames"]) == 15 and c["windows"][0]["end"] is None


def test_unchanged_by_defender_order(demo):
    x = positions(demo[-1].frames)
    y = x.copy()
    y[:, 5:] = x[:, 5:][:, ::-1]
    for key, value in estimate(x).items():
        np.testing.assert_allclose(estimate(y)[key], value)
    with pytest.raises(ValueError):
        estimate(x[:5])
    with pytest.raises(ValueError):
        estimate(x, speed=-1)
    x[0, 0, 0] = np.nan
    with pytest.raises(ValueError):
        estimate(x)


def test_controls(study, demo):
    x = positions(demo[0].frames)
    ws, groups = paths(mask(estimate(x)))
    result = study.movement(x, ws, groups)
    assert result["links"] == 2
    assert result["shared"] == 0
    assert study.interval([1.0] * 7) == [1.0, 1.0]
    assert study.calibrate({"a": ([(20, 0.4)], [0.8]), "b": ([(90, 1)], [3])}, ["a"]) == (50.0, 0.8)


def test_noise(study, demo):
    x = positions(demo[0].frames[:51])
    err = np.ones((51, 10))

    def jitter(rho):
        return study.noise(x, err, 6, rho, np.random.default_rng(8))

    delta = jitter(1) - x
    np.testing.assert_allclose(delta[:, 0], delta[:, -1])
    assert not np.allclose(jitter(0.98), jitter(1))
    assert np.array_equal(jitter(0.98), jitter(0.98))
    err[:, 4] = -1
    assert jitter(1) is None


def test_fold_preprocessing(study, demo):
    x = positions(demo[0].frames)
    ctx = dict(off="one", opp="two", period=1, clock=600, shot=15, start="live", score=2)
    rows = [dict(x=x, ctx=ctx, g=str(i), y=i) for i in range(3)]
    before = study.fold(rows, ["0", "1"], 53, 0.8)
    altered = x.copy()
    altered[51:] = 0
    rows[-1].update(x=altered, scr="future", bhr="future")
    assert before == study.fold(rows, ["0", "1"], 53, 0.8)
    assert before["mse"]["intercept"] == 2.25
    with pytest.raises(ValueError):
        study.fold(rows, ["0", "1", "2"], 53, 0.8)


def test_fresh_data_guard(study, tmp_path):
    import new_games

    manifest = tmp_path / "new.json"
    for g in new_games.KNOWN:
        manifest.write_text(json.dumps(dict.fromkeys([g, *map(str, range(6))], "a")))
        with pytest.raises(ValueError, match="seven distinct"):
            list(new_games.external(tmp_path, manifest))


def test_report(study):
    s = study.check()
    assert s["totals"]["windows"] == 1613
    assert s["chains"]["wins"] == 0 and s["static_chains"]["wins"] == 6
    assert s["offset"]["base"]["n"] == 316
    d = json.loads(study.REPORT.read_text())
    d["games"]["114086"]["totals"]["motion_active"] += 1
    with pytest.raises(ValueError, match="Completion"):
        study.summary(d)


def test_moving_links_do_not_duplicate():
    m = np.zeros((16, 4), dtype=bool)
    m[:10, 0] = True
    m[4:6, 0] = False
    ws, groups = paths(m)
    assert len(ws) == 1 and groups == [[0]] and ws[0]["end"] == 17
