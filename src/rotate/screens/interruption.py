"""A short-horizon film-review signal using the first five opening intervals."""

import json
from importlib.resources import files

import numpy as np

from rotate.screens.film import Row, Screen
from rotate.screens.stability import prefix_features
from rotate.screens.unthrown import estimate, mask, positions


def forecast(clip: Screen) -> Row:
    stop = min([len(clip.frames), *(clip.pass_frames or [])])
    # Scan prefixes until the first three consecutive qualifying samples.
    streak = np.zeros(4, dtype=int)
    for t in range(5, stop):
        ok = mask(estimate(positions(clip.frames[t - 5 : t + 1])))[0]
        streak = (streak + 1) * ok
        if (streak >= 3).any():
            break
    else:
        return dict(state="no_confirmation")
    end = t + 5
    if end >= stop:
        return dict(state="stopped_before_forecast", first=t)
    data = prefix_features(positions(clip.frames[: end + 1]), end)
    if not data:
        return dict(state="already_empty", first=t, frame=end)
    weights = json.loads(files("rotate.screens").joinpath("interruption.json").read_text())

    def score(key: str) -> float:
        x = data["current"] + (data["history"] if key == "history" else [])
        return float(np.clip(np.dot(weights[key], [1.0, *x]), 0, 1))

    return dict(
        state="available",
        first=t,
        frame=end,
        horizon_frames=10,
        observed_interruption_score=score("history"),
        film_queue_score=score("geometry"),
        scope="Seven-game exploratory fit. Early stops without observed loss count as zero.",
    )
