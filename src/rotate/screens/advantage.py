"""AW1. A decision-time race between a direct pass plus release and defensive pressure."""

import argparse
import json
import math
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path

from rotate.screens.film import Row, Screen

DEFENCE = "hsabc"
HZ = 25


@dataclass(frozen=True)
class AdvantageWindow:
    radius: float = 6
    speed: float = 53
    preparation: float = 0.8

    def __post_init__(self) -> None:
        for v in (self.radius, self.speed, self.preparation):
            if type(v) not in (int, float) or not math.isfinite(v) or v <= 0:
                raise ValueError("Use finite positive feet, feet/second and seconds")

    def estimate(self, history: list[Row], player: str) -> Row:
        """Last six samples end at the decision. No outcome fields enter this function."""
        if player not in ("A", "B", "C") or len(history) != 6:
            raise ValueError("Supply A, B or C and six consecutive decision samples")
        before, now = history[0], history[-1]
        flight = math.dist(now["H"], now[player]) / self.speed
        need = flight + self.preparation
        if need > 2:
            raise ValueError("Required time exceeds the two-second projection horizon")
        times = []
        distances = []
        for k in DEFENCE:
            gap = math.dist(now[k], now[player])
            distances.append(gap)
            speed = (math.dist(before[k], before[player]) - gap) * HZ / 5
            times.append(
                0.0
                if gap <= self.radius
                else (gap - self.radius) / speed
                if speed > 0
                else math.inf
            )
        first = min(times)
        return dict(
            player=player,
            gap=min(distances),
            flight=flight,
            need=need,
            pressure=min(2.0, first),
            bounded=first > 2,
            margin=min(2.0, first) - need,
            open=min(distances) > self.radius,
            fits=first > need + 1e-10,
            frames=math.ceil(need * HZ - 1e-10),
        )

    def observe(self, estimate: Row, future: list[Row]) -> Row:
        """Future starts one frame AFTER decision. Caller truncates at first unsupported sample."""
        player = estimate["player"]
        if not estimate["open"]:
            return dict(result="covered", crossing=0)
        for i, f in enumerate(future[: estimate["frames"]], 1):
            if min(math.dist(f[player], f[k]) for k in DEFENCE) <= self.radius:
                return dict(result="closed", crossing=i / HZ)
        return dict(
            result="lasted" if len(future) >= estimate["frames"] else "unknown", crossing=None
        )

    def review(self, rows: list[Row], *, illustrative: bool = False) -> str:
        plays: list[Row] = []
        for raw in rows:
            clip = Screen.model_validate(raw)
            if len(clip.frames) < 26 or any(p["id"] == clip.id for p in plays):
                raise ValueError("Require unique IDs and at least 26 consecutive frames")
            if any(t <= 25 for t in clip.pass_frames or []):
                raise ValueError("Supply clips with the original handler still holding the ball")
            options = []
            for k in "ABC":
                est = self.estimate(clip.frames[20:26], k)
                options.append({**est, **self.observe(est, clip.frames[26:])})
            plays.append(dict(id=clip.id, frames=clip.frames[:76], options=options))
        if not plays:
            raise ValueError("Empty review")
        data = dict(plays=plays, illustrative=illustrative, settings=vars(self))
        return (
            files("rotate.screens")
            .joinpath("advantage.html")
            .read_text()
            .replace(
                "__WINDOWS__",
                json.dumps(data, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c"),
            )
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--illustrative", action="store_true")
    args = parser.parse_args()
    page = AdvantageWindow().review(
        json.loads(args.input.read_text()), illustrative=args.illustrative
    )
    with args.output.open("x", encoding="utf8") as stream:
        stream.write(page)


if __name__ == "__main__":
    main()
