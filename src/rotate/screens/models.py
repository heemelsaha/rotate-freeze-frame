"""Defender-side help against attacker relocation, with adjusted models (contract B3)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import numpy as np

from rotate.screens.measure import Point, distance
from rotate.screens.summary import (
    Rows,
)

CONTEXT = ("handler_pass_out_rate", "screener_shot_rate", "spacer_three_rate")


def help_measures(
    start: dict[str, Point],
    at: dict[str, Point],
    matchups: dict[str, str],
    handler: str,
    screener: str,
    hoop: Point,
) -> dict[str, Any]:
    """Defender movement toward the roller, ball and hoop; attacker movement off his defender."""
    per: dict[str, dict[str, float]] = {}
    for defender, attacker in matchups.items():
        d0, d1 = start[defender], at[defender]
        per[attacker] = {
            "roll": distance(d0, at[screener]) - distance(d1, at[screener]),
            "ball": distance(d0, at[handler]) - distance(d1, at[handler]),
            "sink": distance(d0, hoop) - distance(d1, hoop),
            "reloc": distance(d0, at[attacker]) - distance(d0, start[attacker]),
        }
    for values in per.values():
        values["help"] = max(values["roll"], values["ball"])
    return {
        "HELP": max(v["help"] for v in per.values()),
        "HELP_ROLL": max(v["roll"] for v in per.values()),
        "HELP_BALL": max(v["ball"] for v in per.values()),
        "SINK": max(v["sink"] for v in per.values()),
        "RELOC": max(v["reloc"] for v in per.values()),
        "per_attacker": per,
    }


class NotConverged(ArithmeticError):
    """A Newton fit that did not reach the step tolerance; never silently used."""


def fit_logistic(x: np.ndarray, y: np.ndarray, l2: float, penalise_from: int = 1) -> np.ndarray:
    """L2-penalised logistic regression by Newton steps with step halving.

    The intercept is not penalised. Raises ``NotConverged`` rather than return a fit that did
    not reach the step tolerance, and ``ValueError`` when the outcome has a single class.
    """
    if y.min() == y.max():
        raise ValueError("outcome has a single class")
    penalty = np.full(x.shape[1], l2)
    penalty[:penalise_from] = 0.0

    def loss(w: np.ndarray) -> float:
        z = x @ w
        return float(np.sum(np.logaddexp(0.0, z) - y * z) + 0.5 * np.sum(penalty * w * w))

    weights = np.zeros(x.shape[1])
    current = loss(weights)
    for _ in range(100):
        p = 1.0 / (1.0 + np.exp(-np.clip(x @ weights, -30, 30)))
        gradient = x.T @ (p - y) + penalty * weights
        hessian = (x * (p * (1 - p))[:, None]).T @ x + np.diag(penalty + 1e-9)
        step = np.linalg.solve(hessian, gradient)
        scale = 1.0
        while scale > 1e-6 and loss(weights - scale * step) > current:
            scale /= 2.0
        weights = weights - scale * step
        current = loss(weights)
        if float(np.max(np.abs(scale * step))) < 1e-8:
            return weights
    raise NotConverged("logistic fit did not converge in 100 Newton steps")


Feature = tuple[str, Callable[[dict[str, Any]], float]]


def _field(name: str, scale: float) -> Callable[[dict[str, Any]], float]:
    def value(row: dict[str, Any]) -> float:
        return float(row[name]) / scale

    return value


def base_features(scale: float, season: bool) -> list[Feature]:
    features: list[Feature] = [
        ("show", lambda r: float(r["scr_def_type"] == "show")),
        ("switch", lambda r: float(r["scr_def_type"] == "switch")),
        ("other_coverage", lambda r: float(r["scr_def_type"] not in ("soft", "show", "switch"))),
        ("middle", lambda r: float(r["location_type"] == "middle")),
        ("step_up", lambda r: float(r["location_type"] == "stepUp")),
        ("sag_at_pick_per_5ft", lambda r: r["states"]["0"]["sag"] / scale),
        ("handler_hoop_per_10ft", lambda r: r["handler_hoop_ft"] / 10.0),
    ]
    if season:
        features += [(name, _field(name, 1.0)) for name in CONTEXT]
    return features


def measure_features(names: tuple[str, ...], scale: float) -> list[Feature]:
    return [(f"{n}_per_{scale:g}ft", _field(n, scale)) for n in names]


def design(rows: Rows, features: list[Feature], games: list[str] | None) -> np.ndarray:
    columns = [np.ones(len(rows))] + [
        np.array([f(r) for r in rows], dtype=float) for _, f in features
    ]
    for game in (games or [])[1:]:
        columns.append(np.array([r["game"] == game for r in rows], dtype=float))
    return np.column_stack(columns)


def _standardise(x: np.ndarray, columns: list[int]) -> np.ndarray:
    out = x.copy()
    for column in columns:
        spread = out[:, column].std()
        out[:, column] = (out[:, column] - out[:, column].mean()) / (spread if spread > 0 else 1.0)
    return out


def point_coefficients(
    rows: Rows,
    outcome: list[str],
    features: list[Feature],
    tested: list[str],
    l2: float,
    fixed_effects: bool = True,
) -> dict[str, float]:
    """Coefficients of ``tested`` from one fit, with game fixed effects unless disabled."""
    names = [n for n, _ in features]
    season = [1 + names.index(n) for n in CONTEXT if n in names]
    games = sorted({r["game"] for r in rows}) if fixed_effects else None
    x = _standardise(design(rows, features, games), season)
    y = np.array([r["next_class"] in outcome for r in rows], dtype=float)
    weights = fit_logistic(x, y, l2)
    return {n: float(weights[1 + names.index(n)]) for n in tested}
