"""Artificial fixtures only. These tests provide no external validation."""

import hashlib
import json
from pathlib import Path

import pytest

from rotate.screens.film import Screen

ROOT = Path(__file__).resolve().parents[2]


def test_external_guard_and_evaluation(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import replicate_rs1 as rs

    manifest = tmp_path / "pins.json"
    manifest.write_text(json.dumps({g: "x" for g in sorted(rs.KNOWN)[:7]}))
    with pytest.raises(ValueError, match="canonical"):
        rs.run(tmp_path, manifest)
    case = json.loads((ROOT / "docs/study_b/pass-demo.json").read_text())[0]
    clip = Screen.model_validate(case)
    assert rs.evaluate([clip])["results"]["expanded"]["hits"] is None
    assert rs.evaluate([clip.model_copy(update={"frames": clip.frames[:4]})])["results"] is None
    pins = {}
    for i in range(7):
        g = str(900000 + i)
        rows = []
        for j in range(10):
            c = clip.model_dump()
            c["id"] = f"a{j}"
            c["frames"][0]["a"][1] += (i * 10 + j) * 0.001
            rows.append(dict(game=g, clip=c))
        raw = json.dumps(rows).encode()
        (tmp_path / (g + ".json")).write_bytes(raw)
        pins[g] = hashlib.sha256(raw).hexdigest()
    manifest.write_text(json.dumps(pins))
    assert len(rs.run(tmp_path, manifest)["games"]) == 7
    (tmp_path / (g + ".json")).write_bytes(b"[]")
    with pytest.raises(ValueError, match="digest"):
        rs.run(tmp_path, manifest)


def test_preserve(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import reliability_queue as q

    rows = [
        dict(id=str(i), state="retrospective", loss_frame=t, support=v)
        for i, (t, v) in enumerate([(None, 0.95), (10, 0.3), (15, 0.8)])
    ]
    rows.append(dict(id="missing", state="no_early_opening"))
    order = q.prioritize(rows)
    assert [r["id"] for r in order["queue"]] == ["2", "1", "0"]
    assert order["unsupported"] == rows[3:]
    with pytest.raises(ValueError, match="distinct"):
        q.prioritize(rows * 2)
    with pytest.raises(ValueError, match="retrospective"):
        q.prioritize([dict(id="1", state="forecast")])
