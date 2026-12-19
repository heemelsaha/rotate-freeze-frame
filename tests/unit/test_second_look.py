"""The public package shares the internal modules and commands."""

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


MODULES = ["screens", "screens.unthrown", "screens.decision", "screens.film"]


@pytest.mark.parametrize("name", MODULES)
def test_modules_are_shared_not_copied(name):
    inner = importlib.import_module("rotate." + name)
    assert importlib.import_module("second_look." + name) is inner
    assert inner.__name__ == inner.__spec__.name == "rotate." + name


def test_missing_module_and_resources():
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("second_look.screens.missing")
    page = importlib.resources.files("second_look.screens").joinpath("unthrown.html")
    assert "__CLIPS__" in page.read_text()


def test_module_command_matches_the_internal_one(tmp_path):
    """Compare on one machine, since the last digit can differ between processors."""
    demo = str(ROOT / "docs/study_b/pass-demo.json")
    pages = []
    for package in ("second_look", "rotate"):
        target = tmp_path / f"{package}.html"
        command = [sys.executable, "-m", f"{package}.screens.unthrown"]
        subprocess.run([*command, demo, str(target), "--illustrative"], check=True, cwd=ROOT)
        pages.append(target.read_bytes())
    assert pages[0] == pages[1] and b"const data=" in pages[0]
