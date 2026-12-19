"""Cross-check batch measurement against the original state machine and frozen forecast."""

import json
from pathlib import Path

import numpy as np
import pytest

from rotate.screens.film import Screen
from rotate.screens.outlet import diagnose
from rotate.screens.reliability import draws, events, forecast, measure, review
from rotate.screens.transfer import convert
from rotate.screens.unthrown import positions

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def clips():
    return [
        Screen.model_validate(c)
        for c in json.loads((ROOT / "docs/study_b/pass-demo.json").read_text())
    ]


def test_batch_matches_scalar(clips):
    rng = np.random.default_rng(7)
    for c in clips:
        x = positions(c.frames[:26])
        batch = x + rng.normal(size=(64, *x.shape)) * 0.65
        for trial, (start, role, expiry) in zip(
            batch, zip(*events(batch), strict=True), strict=True
        ):
            r = diagnose(trial, 15, 53, 0.8)
            assert start == r.get("start", -1)
            assert role == ("SABC".index(r["role"]) if "role" in r else -1)
            assert expiry == (r["expiry"] if r["state"] == "lost" else -1)


def test_noise_boundaries(clips):
    x = positions(clips[0].frames[:26])
    assert measure(x, np.zeros(10), 8, 0, 1)["support"] == 1
    a = review(clips[0], np.ones(10))
    assert a == review(clips[0], np.ones(10))
    for key in ("offset", "drift"):
        assert 0 <= a[key]["same"] <= a[key]["rate"] <= 1 - a[key]["unavailable"]
    for radius in (np.zeros(9), -np.ones(10), np.full(10, np.nan)):
        with pytest.raises(ValueError):
            draws(x, radius, 15, 1.0, 7)


def test_early_expiry_at_pass_excluded(clips):
    c = clips[0].model_copy(update={"pass_frames": [15]})
    assert review(c, np.zeros(10))["support"] == 0


@pytest.mark.parametrize("model", ["count", "expanded"])
def test_forecast_prefix(clips, model):
    for c in clips:
        r = forecast(c, model)
        assert sum(r["probabilities"].values()) == pytest.approx(1)
        assert forecast(c.model_copy(update={"frames": c.frames[: r["first"] + 1]}), model) == r
        assert (
            forecast(c.model_copy(update={"pass_frames": [7]}), model)["state"]
            == "insufficient_history"
        )


def test_conversion(tmp_path, clips):
    c = clips[0]
    header = "frame,period,role,player,x,y"
    rows = [
        f"{i + 100},2,{k},player{k},{-x * 0.3048},{-y * 0.3048}"
        for i, f in enumerate(c.frames[:26])
        for k, (x, y) in f.items()
    ]
    p = tmp_path / "sample.csv"

    def convert_rows(lines):
        p.write_text("\n".join([header, *lines]))
        return convert(p, "example", "m", "right", 2, 120)

    got = convert_rows(rows[::-1])
    np.testing.assert_allclose(positions(got.frames), positions(c.frames[:26]))
    assert got.pass_frames == [20]
    assert review(got, np.zeros(10))["loss_frame"] == 15
    for broken in (
        rows[1:],
        rows[:10] + rows[20:],
        rows + rows[:1],
        [rows[0].replace(",2,", ",3,"), *rows[1:]],
        [rows[0].replace("player", "changed"), *rows[1:]],
    ):
        with pytest.raises(ValueError):
            convert_rows(broken)


def test_audit(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import reliability_study as rs

    d = rs.check()
    assert rs.tied(np.ones(4), np.arange(4), 2) == 3
    d["games"]["114243"]["prediction"]["count"]["hits"]["10"] += 1
    with pytest.raises(ValueError, match="baseline"):
        rs.verify(d)
