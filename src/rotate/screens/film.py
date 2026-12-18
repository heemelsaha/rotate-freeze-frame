"""Exploratory film review. All frames are consecutive and use centre-origin feet."""

import argparse
import csv
import hashlib
import json
import math
from collections import Counter
from dataclasses import dataclass
from importlib.resources import files
from itertools import groupby, permutations
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, model_validator

from rotate.screens.models import help_measures
from rotate.screens.timing import lead

ROLES = "HSABChsabc"
LABELS = ("Help", "Unclear", "Relocation")
Row = dict[str, Any]
Point = tuple[float, float]


class Screen(BaseModel):
    """A single contiguous sequence. Frame zero is the screen."""

    model_config = ConfigDict(extra="forbid", strict=True)
    id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
    frames: list[dict[str, list[FiniteFloat]]] = Field(min_length=3)
    pass_frames: list[int] | None = None
    detected: list[bool] | None = None
    max_error_ft: list[FiniteFloat] | None = None

    @model_validator(mode="after")
    def validate_timeline(self) -> "Screen":
        for f in self.frames:
            if set(f) != set(ROLES) or any(
                len(p) != 2 or not -46 <= p[0] <= 0 or abs(p[1]) > 24.7 for p in f.values()
            ):
                raise ValueError("Expected ten roles in the left half court, in feet")
        if self.pass_frames is not None and any(
            not 0 <= t < len(self.frames) for t in self.pass_frames
        ):
            raise ValueError("Pass frame outside timeline")
        for flags in (self.detected, self.max_error_ft):
            if flags is not None and len(flags) != len(self.frames):
                raise ValueError("Quality arrays must align with every frame")
        if self.max_error_ft is not None and min(self.max_error_ft) < 0:
            raise ValueError("Negative tracking error")
        return self


def reading(start: dict[str, Point], frame: dict[str, Point], assignment: str = "ABC") -> list[Any]:
    stats = help_measures(start, frame, dict(zip("abc", assignment, strict=True)), "H", "S", (0, 0))
    pairs = stats["per_attacker"]
    return [
        stats["HELP"],
        stats["RELOC"],
        *[[pairs[k]["help"], pairs[k]["reloc"]] for k in assignment],
    ]


def label(v: list[Any], margin: float) -> str:
    return LABELS[1 + lead(v[0], v[1], margin)]


def change(a: str, b: str) -> str:
    return "Unclear" if "Unclear" in (a, b) else "Stable" if a == b else "Reversal"


def timing_sensitivity(variants: dict[str, str | None], base: str) -> Row:
    """Count paired label changes separately from changes to the review queue."""
    original = change(*base.split(" / "))
    counts: Counter[str] = Counter()
    labels_changed = 0
    for pair in variants.values():
        if pair is None:
            continue
        labels_changed += int(pair != base)
        counts[change(*pair.split(" / "))] += 1
    return dict(
        available=counts.total(),
        unavailable=len(variants) - counts.total(),
        labels_changed=labels_changed,
        result_changed=counts.total() - counts[original],
        results={k: counts[k] for k in ("Reversal", "Unclear", "Stable")},
    )


def contributors(v: list[Any], k: int) -> str:
    return "".join(c for i, c in enumerate("abc") if v[i + 2][k] == v[k])


def timeline(labels: list[str], first: int, fps: int, dwell: int) -> Row:
    runs: list[Row] = []
    cursor = first
    for name, items in groupby(labels):
        n = len(list(items))
        runs.append({"leader": name, "start_frame": cursor, "frames": n})
        cursor += n
    shifts = []
    last = None
    for run in runs:
        if run["leader"] == "Unclear" or int(run["frames"]) < dwell:
            continue
        if last is not None and last != run["leader"]:
            shifts.append(run["start_frame"])
        last = run["leader"]
    return dict(
        runs=runs,
        reversals=len(shifts),
        first_reversal_s=int(shifts[0]) / fps if shifts else None,
        unclear_frames=labels.count("Unclear"),
        terminal_run_frames=runs[-1]["frames"],
    )


@dataclass(frozen=True)
class TimingAudit:
    timestamps: tuple[float, ...] = (1.0, 1.52, 2.0)
    margin_ft: float = 1.0
    fps: int = 25
    radius_ft: float = 0.25
    error_limit_ft: float = 1.0
    dwell_frames: int = 3

    def __post_init__(self) -> None:
        if any(type(v) is not int or v < 1 for v in (self.fps, self.dwell_frames)):
            raise ValueError("Positive integer fps and dwell required")
        if any(
            type(x) not in (int, float) or not math.isfinite(x) or x < 0
            for x in (self.margin_ft, self.radius_ft, self.error_limit_ft)
        ):
            raise ValueError("Expected finite nonnegative thresholds")
        if len(self.timestamps) < 2 or any(
            type(t) not in (int, float)
            or not math.isfinite(t * self.fps)
            or round(t * self.fps) < 1
            or abs(t * self.fps - round(t * self.fps)) > 1e-8
            for t in self.timestamps
        ):
            raise ValueError("Use at least two positive, frame-aligned timestamps")
        object.__setattr__(self, "timestamps", tuple(self.timestamps))
        if self.offsets != sorted(set(self.offsets)):
            raise ValueError("Timestamps must increase strictly")

    @property
    def offsets(self) -> list[int]:
        return [round(t * self.fps) for t in self.timestamps]

    def _analyze(self, s: Screen) -> Row:
        a, b = self.offsets[0], self.offsets[-1]
        if b >= len(s.frames):
            raise ValueError(f"{s.id} ends before the last pause")
        pts = [{k: (v[0], v[1]) for k, v in f.items()} for f in s.frames]
        v = [reading(pts[0], f) for f in pts]
        m = self.margin_ft
        labels = [label(x, m) for x in v]
        endpoints = [v[a], v[b]]
        state = change(labels[a], labels[b])
        pair_states = {
            k: change(label(v[a][i], m), label(v[b][i], m)) for i, k in enumerate("abc", 2)
        }
        ids = [[contributors(p, k) for p in endpoints] for k in (0, 1)]

        def identity(row: list[str]) -> str:
            return (
                "tie" if any(len(x) > 1 for x in row) else "same" if row[0] == row[1] else "changed"
            )

        variants = {}

        def key(i: int, j: int) -> str:
            return labels[i] + " / " + labels[j]

        base = key(a, b)
        for i in range(a - 3, a + 4):
            for j in range(b - 3, b + 4):
                variants[f"{i},{j}"] = key(i, j) if 0 < i < j < len(v) else None
        alternatives = {}
        for perm in permutations("ABC"):
            name = "".join(perm)
            alternatives[name] = " / ".join(label(reading(pts[0], pts[t], name), m) for t in (a, b))
        # Extremal coordinate scenarios shift each attacker radially from its
        # defender's start. These leave help unchanged and stress relocation.
        scenarios = {}
        for sign in (-1, 1):
            altered = []
            for t in (a, b):
                f = pts[t].copy()
                for d in "abc":
                    x, y = pts[0][d]
                    u, w = f[d.upper()]
                    r = math.hypot(u - x, w - y)
                    delta = max(-r, sign * self.radius_ft)
                    f[d.upper()] = (
                        (u + delta * (u - x) / r, w + delta * (w - y) / r) if r else (x + delta, y)
                    )
                altered.append(label(reading(pts[0], f), m))
            scenarios[str(sign)] = " / ".join(altered)
        # Each distance moves by <=2r, each difference by <=4r and the gap by <=8r.
        slack = [abs(p[0] - p[1]) - m for p in endpoints]
        bound = all(abs(x) > 8 * self.radius_ft for x in slack)
        sensitivity = timing_sensitivity(variants, base)
        missing = sensitivity["unavailable"]
        valid = sensitivity["available"]
        changed = sensitivity["labels_changed"]
        switched = sum(x != base for x in alternatives.values())
        detected = None if s.detected is None else all(s.detected[t] for t in [0, *self.offsets])
        quality = (
            None
            if s.max_error_ft is None
            else max(s.max_error_ft[t] for t in [0, *self.offsets]) <= self.error_limit_ft
        )
        fragile = changed or switched or any(x != base for x in scenarios.values())
        grade = (
            "fragile"
            if fragile
            else "indeterminate"
            if missing
            or not bound
            or detected is not True
            or quality is not True
            or state == "Unclear"
            else "stable"
        )
        note = (
            f"{grade.capitalize()}. {changed} of {valid} available pause combinations "
            f"changed an endpoint label ({missing} unavailable). "
            f"{switched} of 5 alternative assignments changed the read. "
            f"Both labels guaranteed within a {self.radius_ft:g} ft displacement bound: "
            f"{'yes' if bound else 'unproven'}. "
            f"Detection check: {detected if detected is not None else 'unknown'}. "
            f"Error check: {quality if quality is not None else 'unknown'}."
        )
        return dict(
            id=s.id,
            frames=[[f[k] for k in ROLES] for f in pts],
            values=v,
            pauses=[labels[t] for t in self.offsets],
            result=state,
            within_pair=pair_states,
            help_pairs=ids[0],
            relocation_pairs=ids[1],
            help_identity=identity(ids[0]),
            relocation_identity=identity(ids[1]),
            clearance_ft=min(slack),
            timeline=timeline(labels[a : b + 1], a, self.fps, 1),
            sustained=timeline(labels[a : b + 1], a, self.fps, self.dwell_frames),
            stress=dict(
                note=note,
                grade=grade,
                jitter=variants,
                timing=sensitivity,
                assignment=alternatives,
                radial=scenarios,
                bounded=bound,
                no_pass=None if s.pass_frames is None else not any(t <= b for t in s.pass_frames),
                detected=detected,
                error_pass=quality,
            ),
        )

    def evaluate(self, screens: list[Row], *, illustrative: bool = False) -> "Review":
        rows = [self._analyze(Screen.model_validate(x)) for x in screens]
        if (
            not rows
            or len({s["id"] for s in rows}) != len(rows)
            or len({len(s["frames"]) for s in rows}) != 1
        ):
            raise ValueError("Use distinct screen IDs and a shared frame count, without padding")
        return Review(
            dict(
                evidence="Illustration" if illustrative else "Private input",
                fps=self.fps,
                margin_ft=self.margin_ft,
                pauses=[self.offsets[0], self.offsets[-1]],
                offsets=self.offsets,
                dwell_frames=self.dwell_frames,
                radius_ft=self.radius_ft,
                error_limit_ft=self.error_limit_ft,
                screens=rows,
            )
        )


@dataclass
class Review:
    data: Row

    def summary(self) -> Row:
        rows = self.data["screens"]

        def counts(block: list[Row]) -> Row:
            flips = [r for r in block if r["result"] == "Reversal"]
            return dict(
                n=len(block),
                rate=len(flips) / len(block) if block else None,
                stress=dict(Counter(r["stress"]["grade"] for r in block)),
                complete_timing=sum(r["stress"]["timing"]["unavailable"] == 0 for r in block),
                changed_on_available_offsets=sum(
                    r["stress"]["timing"]["result_changed"] > 0 for r in block
                ),
                sustained_changes=sum(r["sustained"]["reversals"] > 0 for r in block),
                results=dict(Counter(r["result"] for r in block)),
                within_pair=sum("Reversal" in r["within_pair"].values() for r in block),
                reversal_within_pair=sum("Reversal" in r["within_pair"].values() for r in flips),
                reversal_identity=dict(
                    Counter(r["help_identity"] + "/" + r["relocation_identity"] for r in flips)
                ),
            )

        return {
            "all": counts(rows),
            **{
                k: counts([r for r in rows if r["stress"][k] is True])
                for k in ("detected", "error_pass", "no_pass")
            },
        }

    def plot_stability(self) -> str:
        """Standalone SVG showing each consecutive frame from first to last pause."""
        colors = {"Help": "#187aaa", "Relocation": "#cc5c14", "Unclear": "#c6cfcc"}
        first, last = self.data["pauses"]
        height = 80 + 28 * len(self.data["screens"])
        step = 480 / (1 + last - first)
        bars = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 {height}">',
            '<rect width="100%" height="100%" fill="white"/>',
            '<text x="12" y="21">Blue = help  /  Orange = relocation  /  Grey = unclear</text>',
        ]
        for i, row in enumerate(self.data["screens"]):
            y = 36 + i * 28
            bars.append(f'<text x="12" y="{y + 15}" font-size="12">Screen {i + 1}</text>')
            for j, v in enumerate(row["values"][first : last + 1]):
                color = colors[label(v, self.data["margin_ft"])]
                bars.append(
                    f'<rect x="{120 + j * step}" y="{y}" width="{step}" '
                    f'height="20" fill="{color}"/>'
                )
        bars.append(
            f'<text x="120" y="{height - 10}">Frames {first}–{last} '
            f"at {self.data['fps']} Hz</text></svg>"
        )
        return "".join(bars)

    def html(self) -> str:
        raw = json.dumps(self.data, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
        return (
            files("rotate.screens").joinpath("film.html").read_text().replace("__FILM_DATA__", raw)
        )

    def export_review(self, path: Path) -> None:
        with path.open("x", encoding="utf8") as out:
            out.write(self.html())

    def export(self, output: Path) -> None:
        output.mkdir(parents=True, exist_ok=False)
        self.export_review(output / "review.html")
        (output / "stability.svg").write_text(self.plot_stability())
        (output / "audit.json").write_text(
            json.dumps(self.data | {"summary": self.summary()}, allow_nan=False, indent=2) + "\n"
        )
        with (output / "screens.csv").open("x", newline="") as stream:
            writer = csv.writer(stream)
            keys = ["id", "result", "help_identity", "relocation_identity", "clearance_ft"]
            writer.writerow(
                [
                    *keys,
                    "within_a",
                    "within_b",
                    "within_c",
                    "changes",
                    "sustained_changes",
                    "stress",
                    "first_frame",
                    "last_frame",
                    "fps",
                    "margin_ft",
                    "dwell_frames",
                    "first_lead",
                    "last_lead",
                    "first_change_s",
                    "unclear_frames",
                    "offsets_available",
                    "offsets_unavailable",
                    "offsets_changed_result",
                    "offsets_reversal",
                    "offsets_stable",
                    "offsets_unclear",
                ]
            )
            for r in self.data["screens"]:
                writer.writerow(
                    [
                        *(r[k] for k in keys),
                        *r["within_pair"].values(),
                        r["timeline"]["reversals"],
                        r["sustained"]["reversals"],
                        r["stress"]["grade"],
                        *self.data["pauses"],
                        self.data["fps"],
                        self.data["margin_ft"],
                        self.data["dwell_frames"],
                        r["pauses"][0],
                        r["pauses"][-1],
                        r["timeline"]["first_reversal_s"],
                        r["timeline"]["unclear_frames"],
                        *(
                            r["stress"]["timing"][k]
                            for k in ("available", "unavailable", "result_changed")
                        ),
                        *(
                            r["stress"]["timing"]["results"][k]
                            for k in ("Reversal", "Stable", "Unclear")
                        ),
                    ]
                )
        hashes = {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir())
        }
        (output / "sha256.json").write_text(json.dumps(hashes, indent=2) + "\n")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--timestamps", type=float, nargs="+", default=[1, 1.52, 2])
    p.add_argument("--fps", type=int, default=25)
    p.add_argument("--margin", type=float, default=1)
    p.add_argument("--radius", type=float, default=0.25)
    p.add_argument("--error-limit", type=float, default=1)
    p.add_argument("--dwell", type=int, default=3)
    args = p.parse_args()
    payload = args.input.read_bytes()
    demo = Path(__file__).resolve().parents[3] / "docs/study_b/film-demo.json"
    synthetic = demo.is_file() and payload == demo.read_bytes()
    result = TimingAudit(
        tuple(args.timestamps), args.margin, args.fps, args.radius, args.error_limit, args.dwell
    ).evaluate(json.loads(payload), illustrative=synthetic)
    result.data["input_sha256"] = hashlib.sha256(payload).hexdigest()
    result.export(args.output)
    print(json.dumps(result.summary(), indent=2))


if __name__ == "__main__":
    main()
