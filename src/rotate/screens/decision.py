"""Portable coaching pauses. Blinded pages contain prefixes only."""

import argparse
import json
from importlib.resources import files
from pathlib import Path

import numpy as np

from rotate.screens.chains import OPTIONS
from rotate.screens.film import ROLES, Row, Screen
from rotate.screens.unthrown import Array, estimate, mask, positions, review


def affected(x: Array, t: int, j: int) -> list[str]:
    """Whose last five samples matter to this three-sample run?"""
    if not 7 <= t < len(x) or not 0 <= j < 4:
        raise ValueError("Unsupported boundary")
    actors = [0, j + 1, *range(5, 10)]
    variants = np.repeat(x[None, t - 7 : t + 1], 8, axis=0)
    for i, k in enumerate(actors, 1):
        variants[i, 3:, k] = variants[i, 2, k]
    flags = mask(estimate(variants))[:, :, j]
    return [
        ROLES[k]
        for k, changed in zip(actors, (flags[1:] != flags[0]).any(axis=1), strict=True)
        if changed
    ]


def example(clip: Screen, pause: int, target: str | None = None) -> Row:
    data = review(clip)
    if not 7 <= pause < len(data["frames"]) or (
        target is not None and target not in tuple(OPTIONS)
    ):
        raise ValueError("Invalid pause or destination")
    x = positions(data["frames"])
    jitter = np.random.default_rng(20261218).normal(0, 0.5, (50, 1, 10, 2))
    flags = mask(estimate(x[None, pause - 7 : pause + 1] + jitter)).all(axis=1)
    data.update(pause=pause, target=target, stable=flags.sum(axis=0).tolist())
    for w in data["windows"]:
        if w["end"] is not None:
            w["actors"] = affected(x, w["end"], OPTIONS.index(w["role"]))
    return data


def write_page(path: Path, examples: list[Row], mode: str, packet: str = "") -> None:
    if (
        not examples
        or len({a["id"] for a in examples}) != len(examples)
        or mode not in ("blind", "demo", "private")
    ):
        raise ValueError("Require distinct cases and valid mode")
    if mode == "blind":
        if not packet:
            raise ValueError("Missing form ID")
        examples = [
            dict(id=f"P{i + 1:03}", pause=25, frames=a["frames"][:26])
            for i, a in enumerate(examples)
        ]
        for a in examples:
            Screen.model_validate(dict(id=a["id"], frames=a["frames"]))
            if len(a["frames"]) != 26:
                raise ValueError("Incomplete prefix")
    payload = json.dumps(
        dict(mode=mode, packet=packet, clips=examples), allow_nan=False, separators=(",", ":")
    ).replace("<", r"\u003c")
    with path.open("x") as f:
        f.write(
            files("rotate.screens")
            .joinpath("decision.html")
            .read_text()
            .replace("__DATA__", payload)
        )


def order(rows: list[Row], budget: int, method: str = "pressure") -> list[Row]:
    """Order one-second decisions by pressure time or recent gap change."""
    if budget < 1 or any(r["pause"] != 25 for r in rows):
        raise ValueError("A positive budget and 1 s pauses are required")

    def closing(r: Row) -> float:
        now, old = r["signals"][20], r["signals"][15]
        if method == "pressure":
            return -float(
                min((now[k]["pressure"] for k in OPTIONS if now[k]["gap"] > 6), default=3)
            )
        if method != "close":
            raise ValueError("Unknown queue")
        return float(max((old[k]["gap"] - now[k]["gap"]) * 5 for k in OPTIONS))

    return sorted(rows, key=lambda r: (-closing(r), r["id"]))[:budget]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("clips", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--pause", type=int, default=25)
    p.add_argument("--budget", type=int, help="Select clips at one second")
    p.add_argument("--method", choices=["pressure", "close"], default="pressure")
    p.add_argument("--illustrative", action="store_true")
    args = p.parse_args()
    rows = []
    for a in json.loads(args.clips.read_text()):
        target = a.pop("target", None)
        rows.append(example(Screen.model_validate(a), args.pause, target))
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate clips")
    if args.budget is not None:
        rows = order(rows, args.budget, args.method)
    write_page(args.output, rows, "demo" if args.illustrative else "private")


if __name__ == "__main__":
    main()
