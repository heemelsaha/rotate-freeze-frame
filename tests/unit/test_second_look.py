"""The public package shares the internal modules and runs the same commands."""

import importlib
import importlib.resources
import subprocess
import sys
from pathlib import Path

import pytest

import rotate
import second_look

ROOT = Path(__file__).resolve().parents[2]


def test_public_names_are_the_internal_objects():
    assert second_look.__version__ == rotate.__version__
    for name in ("analyze", "AdvantageWindow", "ExposureAudit", "TimingAudit"):
        assert getattr(second_look, name) is getattr(rotate, name)
    with pytest.raises(AttributeError):
        _ = second_look.missing


@pytest.mark.parametrize(
    "name", ["screens", "screens.unthrown", "screens.decision", "screens.film"]
)
def test_modules_are_shared_not_copied(name):
    inner = importlib.import_module("rotate." + name)
    assert importlib.import_module("second_look." + name) is inner
    assert inner.__name__ == inner.__spec__.name == "rotate." + name


def test_missing_module_and_resources():
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("second_look.screens.missing")
    page = importlib.resources.files("second_look.screens").joinpath("unthrown.html")
    assert "__CLIPS__" in page.read_text()


def test_module_command_writes_the_published_page(tmp_path):
    target = tmp_path / "replay.html"
    command = [sys.executable, "-m", "second_look.screens.unthrown"]
    demo = str(ROOT / "docs/study_b/pass-demo.json")
    subprocess.run([*command, demo, str(target), "--illustrative"], check=True, cwd=ROOT)
    assert target.read_bytes() == (ROOT / "docs/unthrown.html").read_bytes()
