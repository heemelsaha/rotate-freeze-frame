"""Regenerate the public, invented corner-help example."""

import json
from pathlib import Path

from rotate.screens.exposure import ExposureAudit

ROOT = Path(__file__).resolve().parents[1]


def smooth(t):
    u = min(1, max(0, t))
    return u * u * (3 - 2 * u)


def examples():
    plays = []
    for label, delay in [("Late", 0.8), ("Early", 0), ("No-fill", 3), ("Stay", 3)]:
        frames = []
        for i in range(51):
            t = i / 25
            drive = smooth(t)
            fill = smooth(t - delay)
            frames.append(
                dict(
                    H=[-16 - 8 * drive, 3 - 6 * drive],
                    h=[-18 - 4 * drive, 6 - 6 * drive],
                    S=[-21 - 6 * drive, -2 + 5 * drive],
                    s=[-24 - 6 * drive, 0 + 6 * drive],
                    A=[-35, 21],
                    a=[-34, 16],
                    B=[-25, -19],
                    b=[-28 - 7 * fill, -15 - 4 * fill],
                    C=[-39, -21],
                    c=[-39 + 6 * drive, -17 + 6 * drive] if label != "Stay" else [-39, -17],
                )
            )
        plays.append(dict(id=label, frames=frames))
    return plays


if __name__ == "__main__":
    rows = examples()
    (ROOT / "docs/study_b/help-demo.json").write_text(
        json.dumps(rows, separators=(",", ":")) + "\n"
    )
    (ROOT / "docs/help.html").write_text(ExposureAudit().review(rows, illustrative=True))
