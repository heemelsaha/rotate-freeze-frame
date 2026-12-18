"""Four invented plays only. No tracking files or reviewer responses are read."""

import json
from pathlib import Path

from rotate.screens.film import ROLES, TimingAudit

ROOT = Path(__file__).resolve().parents[1]


def examples():
    raw = json.loads(
        (ROOT / "docs/timing.html").read_text().split("const frames=")[1].split(";")[0]
    )

    def point(t):
        i, r = divmod(t, 2)
        pos = [(a + (b - a) * r / 2) / 10 for a, b in zip(raw[i], raw[min(i + 1, 25)], strict=True)]
        return {k: pos[j * 2 : j * 2 + 2] for j, k in enumerate(ROLES)}

    plays = [dict(id="Play-01", frames=[point(t) for t in range(51)])]

    def ease(t):
        x = max(0, min(t, 1))
        return x * x * (3 - 2 * x)

    for i in range(2, 5):
        frames = []
        for j in range(51):
            f = point(0)
            t = j / 25
            early, late = ease(t), ease(t - 1)
            f["H"] = [-13 - 5 * early - 3 * late, 3 + 6 * early]
            f["h"] = [-15.5 - 5 * early - 2 * late, 4.5 + 6 * early]
            f["S"] = [-16 - 5 * late, 0.5 - 3 * late]
            f["s"] = [-18.5 - 5 * late, 1.5 - 3 * late]
            f["B"] = [-21 + (7 * early - 6 * late if i == 2 else 2 * early), -14]
            f["b"] = [-24 + 2 * early, -11 + (6 * late if i == 2 else 0)]
            f["c"] = [
                -37 + (1 * early + 6 * late if i == 2 else (7 if i == 3 else 2) * early),
                -15 + 3 * late,
            ]
            if i == 4 and j < 25:
                # A short retreat makes the earlier read sensitive to pause timing.
                f["c"][0] += 1.6 * ease(t / 0.84) * (1 - ease((t - 0.84) / 0.16))
            frames.append(f)
        plays.append(dict(id=f"Play-0{i}", frames=frames))
    return plays


if __name__ == "__main__":
    plays = examples()
    review = TimingAudit().evaluate(plays, illustrative=True)
    (ROOT / "docs/film.html").write_text(review.html())
    (ROOT / "docs/study_b/film-demo.json").write_text(
        json.dumps(plays, separators=(",", ":")) + "\n"
    )
    print(review.summary())
