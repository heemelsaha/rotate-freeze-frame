import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

from rotate import TimingAudit
from rotate.screens.film import timeline
from rotate.screens.timing import compare_pauses

ROOT = Path(__file__).resolve().parents[2]
DEMO = ROOT / "docs/study_b/film-demo.json"


def examples():
    return json.loads(DEMO.read_text())


def test_demo_identical_to_illustrations(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    from film_demo import examples as make

    assert make() == examples()
    review = TimingAudit().evaluate(examples(), illustrative=True)
    assert review.html() == (ROOT / "docs/film.html").read_text()
    assert review.summary()["all"]["results"] == {"Stable": 1, "Reversal": 2, "Unclear": 1}
    assert review.summary()["all"]["reversal_within_pair"] == 2
    assert review.summary()["detected"]["rate"] is None
    assert review.data["screens"][0]["relocation_identity"] == "tie"
    for original, row in zip(examples(), review.data["screens"], strict=True):
        frames = original["frames"]
        pair = compare_pauses(
            frames[0],
            frames[25],
            frames[50],
            handler="H",
            screener="S",
            matchups=dict(a="A", b="B", c="C"),
        )
        assert pair.first.leader == row["pauses"][0].lower()
        assert pair.last.leader == row["pauses"][-1].lower()
        assert row["result"] == {None: "Unclear", False: "Stable", True: "Reversal"}[pair.switched]
        assert len(row["stress"]["assignment"]) == 6
        assert len(row["stress"]["jitter"]) == 49
        assert row["stress"]["jitter"]["25,53"] is None
        assert len(row["timeline"]["runs"]) >= 1


def test_duration_does_not_join_discontinuous_runs():
    seq = ["Help", "Help", "Relocation", "Unclear", "Relocation", "Help", "Help"]
    assert timeline(seq, 25, 25, 1)["first_reversal_s"] == 27 / 25
    assert timeline(seq, 25, 25, 1)["reversals"] == 2
    assert timeline(seq, 25, 25, 2)["reversals"] == 0
    assert timeline(seq, 25, 25, 2)["unclear_frames"] == 1


def test_quality_masks_and_margin():
    s = examples()[0]
    s.update(detected=[True] * 51, max_error_ft=[0.2] * 51, pass_frames=[])
    s["detected"][38] = False
    out = TimingAudit(margin_ft=3, radius_ft=0).evaluate([s])
    assert out.summary()["detected"]["n"] == 0
    assert out.summary()["error_pass"]["n"] == 1
    assert out.summary()["no_pass"]["n"] == 1
    row = out.data["screens"][0]
    assert row["result"] == "Unclear"
    assert row["stress"]["bounded"]
    assert row["stress"]["radial"]["1"] == row["stress"]["assignment"]["ABC"]
    s["pass_frames"] = [50]
    assert TimingAudit().evaluate([s]).summary()["no_pass"]["n"] == 0


@pytest.mark.parametrize(
    "bad",
    [
        dict(timestamps=[1, 1]),
        dict(timestamps=[1.01, 2]),
        dict(radius_ft=-1),
        dict(fps=0),
        dict(margin_ft=math.nan),
        dict(dwell_frames=0),
    ],
)
def test_invalid_settings(bad):
    with pytest.raises(ValueError):
        TimingAudit(**bad)


@pytest.mark.parametrize(
    "bad",
    [
        {"id": "=1+1"},
        {"id": "</script>"},
        {"detected": [False]},
        {"max_error_ft": [-1] * 51},
        {"pass_frames": [51]},
        {"extra": "unexpected"},
    ],
)
def test_reject_bad_input(bad):
    with pytest.raises(ValueError):
        TimingAudit().evaluate([examples()[0] | bad])


def test_ten_players_and_matched_support():
    a, b = examples()[:2]
    with pytest.raises(ValueError):
        TimingAudit().evaluate([a, a])
    with pytest.raises(ValueError):
        TimingAudit().evaluate([a, b | {"frames": b["frames"][:-1]}])
    a["frames"][17].pop("h")
    with pytest.raises(ValueError):
        TimingAudit().evaluate([a])


def test_cli_and_no_overwrite(tmp_path):
    dest = tmp_path / "film"
    subprocess.run([sys.executable, "-m", "rotate.screens.film", str(DEMO), str(dest)], check=True)
    import hashlib

    files = json.loads((dest / "sha256.json").read_text())
    assert set(files) == {"review.html", "audit.json", "screens.csv", "stability.svg"}
    for name, h in files.items():
        assert hashlib.sha256((dest / name).read_bytes()).hexdigest() == h
    with pytest.raises(FileExistsError):
        TimingAudit().evaluate(examples()).export(dest)


@pytest.mark.parametrize(
    "config",
    [
        {"timestamps": (1e-15, 1)},
        {"timestamps": (True, 2)},
        {"timestamps": (1, 1e308)},
        {"margin_ft": True},
        {"radius_ft": False},
        {"error_limit_ft": True},
    ],
)
def test_reject_bad_time_and_boolean_distances(config):
    with pytest.raises(ValueError):
        TimingAudit(**config)


def test_settings_do_not_follow_mutated_input():
    pauses = [1.0, 2.0]
    audit = TimingAudit(timestamps=pauses)
    pauses[0] = 0
    assert audit.offsets == [25, 50]


def test_timing_sensitivity_distinguishes_labels_from_classification():
    from rotate.screens.film import timing_sensitivity

    stats = timing_sensitivity(
        {"a": "Help / Relocation", "b": "Relocation / Help", "c": "Unclear / Help", "d": None},
        "Help / Relocation",
    )
    assert stats["labels_changed"] == 2
    assert stats["result_changed"] == 1
    assert stats["available"] == 3 and stats["unavailable"] == 1
    assert stats["results"] == dict(Reversal=2, Stable=0, Unclear=1)


def test_full_support_independent_endpoint_check():
    for sample in examples():
        r = TimingAudit(timestamps=(0.88, 1.52, 1.88)).evaluate([sample]).data["screens"][0]
        timings = r["stress"]["timing"]
        assert timings["available"] == 49 and timings["unavailable"] == 0
        assert sum(timings["results"].values()) == 49
        assert timings["result_changed"] <= timings["labels_changed"]
        for ij, reading in r["stress"]["jitter"].items():
            i, j = map(int, ij.split(","))
            f = sample["frames"]
            expected = compare_pauses(
                f[0], f[i], f[j], handler="H", screener="S", matchups={"a": "A", "b": "B", "c": "C"}
            )
            assert reading == f"{expected.first.leader.title()} / {expected.last.leader.title()}"


def test_exported_summary_matches_rows(tmp_path):
    import csv

    review = TimingAudit().evaluate(examples())
    review.export(tmp_path / "out")
    with (tmp_path / "out/screens.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        assert None not in row
        assert int(row["offsets_available"]) + int(row["offsets_unavailable"]) == 49
        assert int(row["offsets_available"]) == sum(
            int(row["offsets_" + key]) for key in ("reversal", "stable", "unclear")
        )
        assert (row["first_frame"], row["last_frame"]) == ("25", "50")
