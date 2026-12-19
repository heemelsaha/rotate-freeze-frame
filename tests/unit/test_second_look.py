"""The public package shares the internal modules and commands."""

import importlib
import importlib.resources
import json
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
    (tmp_path / "index.html").write_text("")  # Keep the links between pages.
    pages = []
    for package in ("second_look", "rotate"):
        target = tmp_path / f"{package}.html"
        command = [sys.executable, "-m", f"{package}.screens.unthrown"]
        subprocess.run([*command, demo, str(target), "--illustrative"], check=True, cwd=ROOT)
        pages.append(target.read_bytes())
    assert pages[0] == pages[1] and b"const data=" in pages[0]


DEMO = ROOT / "docs/study_b/pass-demo.json"


def command(*args):
    return subprocess.run(
        [sys.executable, "-m", *map(str, args)], cwd=ROOT, capture_output=True, text=True
    )


def test_mistakes_get_one_plain_line(tmp_path):
    page = tmp_path / "page.html"
    page.write_text("mine")
    clip = json.loads(DEMO.read_text())[0]
    cases = {
        "single.json": (clip, "square brackets"),
        "empty.json": ([], "at least one clip"),
        "twice.json": ([clip, clip], "its own id"),
        "name.json": ([dict(clip, id="a b")], "clip id"),
    }
    runs = [(DEMO, page, "already exists"), (tmp_path / "no.json", page, "was not found")]
    for name, (data, message) in cases.items():
        (tmp_path / name).write_text(json.dumps(data))
        runs.append((tmp_path / name, tmp_path / "new.html", message))
    (tmp_path / "broken.json").write_text("[{")
    runs.append((tmp_path / "broken.json", tmp_path / "new.html", "not valid JSON"))
    for source, target, message in runs:
        result = command("second_look.screens.unthrown", source, target)
        assert result.returncode == 1 and message in result.stderr, result.stderr
        assert len(result.stderr.splitlines()) == 1
    assert page.read_text() == "mine" and not (tmp_path / "new.html").exists()


def test_metres_labelled_feet_are_refused(tmp_path):
    frames = json.loads(DEMO.read_text())[0]["frames"]
    source = tmp_path / "play.csv"
    rows = ["frame,period,role,player,x,y"]
    for t, frame in enumerate(frames):
        rows += [f"{t},1,{k},{k},{x * 0.3048},{y * 0.3048}" for k, (x, y) in frame.items()]
    source.write_text("\n".join(rows))
    base = ["second_look.screens.transfer", source, "--period", 1, "--id", "a", "--attack", "left"]
    wrong = command(*base, "--unit", "ft")
    assert wrong.returncode == 1 and "look like metres" in wrong.stderr and not wrong.stdout
    right = command(*base, "--unit", "m")
    assert right.returncode == 0
    found = json.loads(right.stdout)[0]["frames"][0]["H"]
    assert found == pytest.approx(frames[0]["H"], abs=1e-9)


def test_generated_page_links_work(tmp_path):
    alone, beside = tmp_path / "alone.html", tmp_path / "site/page.html"
    beside.parent.mkdir()
    (beside.parent / "index.html").write_text("")
    for target in (alone, beside):
        args = (DEMO, target, "--illustrative")
        assert command("second_look.screens.unthrown", *args).returncode == 0
    assert 'href="https://heemelsaha.github.io/second-look/decision.html"' in alone.read_text()
    assert 'href="decision.html"' in beside.read_text()
