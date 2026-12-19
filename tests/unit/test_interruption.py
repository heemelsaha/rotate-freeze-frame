"""Application score boundaries on invented clips."""

import json
from pathlib import Path

import pytest

import rotate


@pytest.fixture
def relay():
    return json.loads(
        (Path(__file__).resolve().parents[2] / "docs/study_b/pass-demo.json").read_text()
    )[0]


def test_no_future_frames(relay):
    result = rotate.analyze(relay).next_interruption()
    assert result["frame"] == 12 and result["first"] == 7
    assert 0 <= result["observed_interruption_score"] <= 1
    assert 0 <= result["film_queue_score"] <= 1
    relay["frames"][13:] = [relay["frames"][0]] * (len(relay["frames"]) - 13)
    assert rotate.analyze(relay).next_interruption() == result
    relay["pass_frames"] = [13]
    assert rotate.analyze(relay).next_interruption() == result


def test_early_stop(relay):
    relay["pass_frames"] = [12]
    assert rotate.analyze(relay).next_interruption()["state"] == "stopped_before_forecast"
    relay["pass_frames"] = [7]
    assert rotate.analyze(relay).next_interruption()["state"] == "no_confirmation"


def test_empty_at_prediction(relay):
    for f in relay["frames"][8:13]:
        for d, o in zip("sabc", "SABC", strict=True):
            f[d] = f[o]
    assert rotate.analyze(relay).next_interruption()["state"] == "already_empty"
