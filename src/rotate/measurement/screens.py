"""Construct the existing C1 population without changing B5."""

from collections import Counter
from typing import Any

from rotate.screens.events import NON_TERMINAL
from rotate.screens.run import eligible
from rotate.screens.summary import Rows

THIRD = ["third_three", "third_two", "third_rim"]


def population(
    rows: Rows,
    offset: int = 38,
    *,
    nearest: bool = False,
    detected: bool = False,
    no_early_pass: bool = False,
) -> tuple[Rows, dict[str, Any]]:
    if len({r["pick_id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate pick IDs")
    subset = eligible(rows, offset, detected=detected, no_early_pass=no_early_pass)
    kept = {r["pick_id"] for r in subset}
    reasons = Counter(r["next_class"] for r in rows if r["pick_id"] not in kept)
    result: Rows = []
    missing = 0
    for r in subset:
        if r["next_class"] in NON_TERMINAL:
            continue
        variant = "nearest" if nearest else str(offset)
        h = (
            r.get("help")
            if offset == 38 and not nearest
            else r.get("help_variants", {}).get(variant)
        )
        if h is None or "handler_pass_out_rate" not in r:
            missing += 1
            continue
        result.append(r | {"HELP": h["HELP"], "RELOC": h["RELOC"]})
    return result, dict(
        input=len(rows),
        ineligible_by_class=dict(reasons),
        eligible=len(subset),
        nonterminal=len(subset) - len(result) - missing,
        missing=missing,
        n=len(result),
        events=sum(r["next_class"] in THIRD for r in result),
    )
