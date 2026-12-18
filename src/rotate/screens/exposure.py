"""HC1. Screen-time matchups and changing nearest-defender space, in feet."""

import argparse
import json
import math
from dataclasses import dataclass
from importlib.resources import files
from itertools import pairwise
from pathlib import Path

from rotate.screens.film import ROLES, Row, Screen

DEFENDERS = "hsabc"


def gap(frame: dict[str, list[float]], player: str) -> tuple[float, str]:
    """Tied defenders are retained together."""
    distances = {k: math.dist(frame[k], frame[player]) for k in DEFENDERS}
    closest = min(distances.values())
    return closest, "".join(
        k for k, v in distances.items() if math.isclose(v, closest, abs_tol=1e-9)
    )


@dataclass(frozen=True)
class ExposureAudit:
    """Two seconds from screen onset at 25 Hz. Thresholds are review settings."""

    help_ft: float = 2
    growth_ft: float = 2
    anchor: int = 25

    def __post_init__(self) -> None:
        if any(
            type(x) not in (int, float) or not math.isfinite(x) or x <= 0
            for x in (self.help_ft, self.growth_ft)
        ):
            raise ValueError("Require positive finite distances")
        if type(self.anchor) is not int or not 1 <= self.anchor <= 47:
            raise ValueError("Leave three follow-up samples")

    def measure(self, row: Row) -> Row:
        screen = Screen.model_validate(row)
        if len(screen.frames) < 51:
            raise ValueError("Need all 51 frames at 25 Hz")
        frames = screen.frames[:51]
        start, at = frames[0], frames[self.anchor]
        scores = {
            k: max(math.dist(start[k], at[j]) - math.dist(at[k], at[j]) for j in "HS")
            for k in "abc"
        }
        best = max(scores.values())
        leaders = [k for k, v in scores.items() if math.isclose(v, best, abs_tol=1e-9)]
        base = dict(id=screen.id, help_ft=best)
        if best < self.help_ft or len(leaders) != 1:
            return dict(**base, status="below" if best < self.help_ft else "tie")
        helper = leaders[0]
        player = helper.upper()
        dist, nearest = zip(*(gap(frame, player) for frame in frames), strict=True)
        pair = [math.dist(f[helper], f[player]) for f in frames]
        growth = [v - dist[0] for v in dist]
        marked = [v >= self.growth_ft for v in growth]
        i = self.anchor
        flagged = marked[i]
        closure = (
            next((j for j in range(i + 1, 49) if not any(marked[j : j + 3])), None)
            if flagged
            else None
        )
        other = sum(
            gap(at, k)[0] - gap(start, k)[0] >= self.growth_ft for k in "ABC" if k != player
        )
        return dict(
            **base,
            status="flagged" if flagged else "below_gap",
            helper=helper,
            player=player,
            nearest=nearest[i],
            closer_teammate=helper not in nearest[i],
            pair_growth_ft=pair[i] - pair[0],
            growth_ft=growth[i],
            other_flags=other,
            closure_s=None if closure is None else (closure - i) / 25,
            above_s=sum(marked[i:50]) / 25,
            end_flag=marked[50],
            nearest_ft=list(dist),
            pair_ft=pair,
            changes=[j for j, _ in enumerate(pairwise(nearest), 1) if nearest[j] != nearest[j - 1]],
        )

    def evaluate(self, rows: list[Row]) -> Row:
        plays = [self.measure(row) for row in rows]
        if not plays or len({r["id"] for r in plays}) != len(plays):
            raise ValueError("Supply a nonempty batch with unique screen IDs")
        selected = [r for r in plays if "helper" in r]
        flagged = [r for r in selected if r["status"] == "flagged"]
        widened = [r for r in selected if r["pair_growth_ft"] >= self.growth_ft]
        closed = [r for r in flagged if r["closure_s"] is not None]
        return dict(
            total=len(plays),
            below=sum(r["status"] == "below" for r in plays),
            ties=sum(r["status"] == "tie" for r in plays),
            selected=len(selected),
            original_wider=len(widened),
            both=sum(r["status"] == "flagged" for r in widened),
            closer_among_wider=sum(r["closer_teammate"] for r in widened),
            flagged=len(flagged),
            others=sum(r["other_flags"] for r in selected),
            other_total=2 * len(selected),
            closed=len(closed),
            unresolved=len(flagged) - len(closed),
            still_above=sum(r["end_flag"] for r in flagged),
            mean_above_s=sum(r["above_s"] for r in flagged) / len(flagged) if flagged else None,
            closer=sum(r["closer_teammate"] for r in selected),
        )

    def review(self, rows: list[Row], *, illustrative: bool = False) -> str:
        summary = self.evaluate(rows)
        data = dict(
            summary=summary,
            anchor=self.anchor,
            threshold=self.growth_ft,
            minimum=self.help_ft,
            illustrative=illustrative,
            roles=ROLES,
            plays=[
                dict(**self.measure(r), frames=[[f[k] for k in ROLES] for f in r["frames"][:51]])
                for r in rows
            ],
        )
        template = files("rotate.screens").joinpath("exposure.html").read_text()
        return template.replace(
            "__REPORT__", json.dumps(data, allow_nan=False).replace("<", r"\u003c")
        )


def sensitivity(rows: list[Row]) -> Row:
    return {
        f"{h}/{g}/{t}": ExposureAudit(h, g, t).evaluate(rows)
        for h, g, t in [(h, g, 25) for h in (1, 2, 3) for g in (1, 2, 3)] + [(2, 2, 22), (2, 2, 28)]
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--illustrative", action="store_true")
    args = parser.parse_args()
    rows = json.loads(args.input.read_text())
    page = ExposureAudit().review(rows, illustrative=args.illustrative)
    with args.output.open("x") as out:
        out.write(page)
    print(json.dumps(sensitivity(rows), indent=2))
