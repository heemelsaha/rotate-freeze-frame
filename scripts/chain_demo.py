"""Generate three invented sequences, without any game coordinates."""

import json
from pathlib import Path

from rotate.screens.chains import analyze
from rotate.screens.film import Screen


def demo():
    for name, offset in [("Relay", 0), ("Late", 12), ("Stay", 70)]:
        frames = []
        for i in range(76):

            def ramp(start, i=i):
                u = min(1, max(0, (i - start) / 15))
                return 6 * u * u * (3 - 2 * u)

            frames.append(
                dict(
                    H=[-16, 0],
                    h=[-20, 0],
                    S=[-24, -6],
                    s=[-27, -5],
                    A=[-37, 21],
                    a=[-37, 10 + ramp(9)],
                    B=[-13, 20],
                    b=[-17 - ramp(10 + offset) + ramp(34 + offset), 20],
                    C=[-11, -20],
                    c=[-15 - ramp(35 + offset), -20],
                )
            )
        yield dict(id=name, frames=frames)


if __name__ == "__main__":
    clips = list(demo())
    for r in clips:
        play = analyze(Screen.model_validate(r))
        print(play["id"], play["windows"], play["chains"])
    (Path(__file__).resolve().parents[1] / "docs/study_b/chain-demo.json").write_text(
        json.dumps(clips, separators=(",", ":")) + "\n"
    )
