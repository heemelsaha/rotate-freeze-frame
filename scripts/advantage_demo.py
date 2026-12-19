"""Invented examples of pressure arriving before or after a pass and release."""

import json
from pathlib import Path

from rotate.screens.advantage import AdvantageWindow

ROOT = Path(__file__).resolve().parents[1]


def examples():
    plays = []
    for title, rate, turn in [("Race", 10, False), ("Hold", 2, False), ("Brake", 10, True)]:
        frames = []
        for i in range(76):
            t = i / 25 - 1
            drift = max(-0.5, t)
            # A is farther away. Its defender starts fast but brakes in the third clip.
            x = min(20, 12 - rate * (min(t, 0.24) if turn else t))
            f = dict(
                H=[-18, 0],
                h=[-21, 2.5],
                S=[-24, 5],
                s=[-27, 6],
                A=[-39, 21],
                a=[-39, 21 - max(2, x)],
                B=[-23, -19],
                b=[-23, -11 - 1.25 * drift],
                C=[-40, -16],
                c=[-37, -13],
            )
            frames.append({k: [round(v, 3) for v in pair] for k, pair in f.items()})
        plays.append(dict(id=title, frames=frames))
    return plays


if __name__ == "__main__":
    rows = examples()
    (ROOT / "docs/study_b/window-demo.json").write_text(
        json.dumps(rows, separators=(",", ":")) + "\n"
    )
    (ROOT / "docs/window.html").write_text(AdvantageWindow().review(rows, illustrative=True))
