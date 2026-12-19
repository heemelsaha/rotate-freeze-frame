"""Every result and figure in the README comes from the saved evidence."""

import json
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
README = (ROOT / "README.md").read_text(encoding="utf-8")


def saved(name):
    return json.loads((ROOT / f"artifacts/validation/{name}.json").read_text())


def test_figures_match_the_saved_results():
    script = runpy.run_path(str(ROOT / "scripts/readme_figures.py"))
    assert (ROOT / "docs/figures/openings.svg").read_text(encoding="utf-8") == script["openings"]()
    for name in ("play.gif", "openings.svg"):
        assert (ROOT / "docs/figures" / name).is_file()
        assert f"](docs/figures/{name})" in README
    assert README.count("![") == 2 and len(README.split()) <= 1000
    (_, start, end), (_, second, _), (_, third, _) = script["WINDOWS"]
    for words in (
        f"C is open in the corner from {start / 25:.2f} to {end / 25:.2f} seconds",
        f"until A at {second / 25:.2f}, then B at {third / 25:.2f}",
        f"passes to A at {script['PASS'] / 25:.2f}",
    ):
        assert words in README, words


def test_numbers_match_the_saved_results():
    wait, outlet = saved("wt1"), saved("lo1")["horizons"]["15"]
    plays, model = wait["horizons"]["15"], saved("br1")
    state = plays["states"]
    closed = outlet["covered"] + outlet["lost"]
    followed = outlet["covered_full"]["n"] + outlet["lost_full"]["n"]
    scores = model["summary"]["15"]["scores"]
    group = model["groups"]["all"]
    low, high = (bound[3] for bound in group["conditional_bounds"])
    repeat = saved("rs1")["repeats"]["offset"]["1"]["rate"]
    means = wait["queues"]["10"]["means"]
    assert state["better"] == 6 and scores["ridge"]["log"]["wins"] == 0
    for words in (
        f"after {plays['total']} ball screens",
        f"Of the {plays['total']} plays, {plays['initial']} had an opening",
        f"On {closed} the window closed first, and on {outlet['lost']} of those",
        f"A pass came first on {plays['unknown_pass']} plays",
        f"{followed} of the {closed} closures",
        f"{state['empty'] + state['multiple']} had no option left",
        f"{state['better'] + state['other']} had a new one",
        "Only six of the new ones",
        f"{group['conditional'][3]:.1%} of closures",
        f"{low:.1%} to {high:.1%}",
        f"{scores['ridge']['log']['mean']:.3f} against {scores['hierarchical']['log']['mean']:.3f}",
        f"{repeat:.1%} of the time",
        f"found {round(7 * means['pressure'])} closing windows in 70 clips",
        f"leads to another's, found {round(7 * means['chain'])}",
    ):
        assert words in README, words
