"""Reproduce the two endpoints of the invented animation with no data download."""

import argparse
import json
from pathlib import Path

from rotate.screens.timing import compare_pauses


def demo(margin):
    html = (Path(__file__).resolve().parents[1] / "docs/timing.html").read_text()
    frames = json.loads(html.split("const frames=")[1].split(";")[0])

    def positions(t):
        index, fraction = divmod(t, 8)
        a, b = frames[index], frames[min(index + 1, len(frames) - 1)]
        xy = [(x + (y - x) * fraction / 8) / 10 for x, y in zip(a, b, strict=True)]
        return {name: (xy[i * 2], xy[i * 2 + 1]) for i, name in enumerate("HSABChsabc")}

    return compare_pauses(
        positions(0),
        positions(100),
        positions(200),
        handler="H",
        screener="S",
        matchups={"a": "A", "b": "B", "c": "C"},
        margin_ft=margin,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--margin", type=float, default=1.0, help="Strict lead in feet")
    result = demo(parser.parse_args().margin)
    for t, reading in enumerate((result.first, result.last), 1):
        print(
            f"{t} s   help {reading.help_ft:.1f} ft   "
            f"relocation {reading.relocation_ft:.1f} ft   {reading.leader}"
        )
    print("Switch:", {True: "yes", False: "no", None: "unclear"}[result.switched])
