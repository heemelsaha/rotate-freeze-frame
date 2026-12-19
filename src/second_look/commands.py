"""Run the installed commands with plain error messages and working page links."""

import csv
import importlib
import json
import sys
from functools import partial
from pathlib import Path
from typing import Any

from pydantic import ValidationError

SITE = "https://heemelsaha.github.io/second-look/"
PAGES = ("index.html", "decision.html", "unthrown.html")
HINTS = {
    "Need unique clips": "Supply at least one clip and give each clip its own id",
    "Need unique clip IDs": "Supply at least one clip and give each clip its own id",
    "Duplicate clips": "Give each clip its own id",
    "Require distinct cases and valid mode": "Supply at least one clip",
    "Invalid pause or destination": "The pause must be frame 7 or later and before the clip "
    "or first pass ends. Targets must be S, A, B or C",
    "could not convert string to float: ''": "A coordinate is blank",
    "Invalid frame, period or role": "Every row needs a frame of 0 or more, the period given "
    "with --period, a role from HSABChsabc and a player",
}


def explain(error: Exception) -> str:
    if isinstance(error, FileExistsError):
        return f"{error.filename} already exists. Choose another name or delete it first"
    if isinstance(error, FileNotFoundError):
        return f"{error.filename} was not found. Check the file and folder names"
    if isinstance(error, json.JSONDecodeError):
        return "The clip file is not valid JSON. Convert a CSV with second-look-import"
    if isinstance(error, ValidationError):
        first = error.errors()[0]
        if not first["loc"] and first["type"] == "model_type":
            return "Expected a list of clips. Put square brackets around a single clip"
        if first["loc"] == ("id",) and first["type"] == "string_pattern_mismatch":
            return "A clip id needs 1 to 64 letters, digits, dots, dashes or underscores"
        where = ".".join(map(str, first["loc"]))
        return (where + ": " if where else "") + first["msg"].removeprefix("Value error, ")
    return HINTS.get(str(error), str(error))


def check_units(arguments: list[str]) -> None:
    """Refuse a file labelled feet when every position fits a court in metres."""
    if "m" in arguments or any(a.startswith("--unit") and a.endswith("=m") for a in arguments):
        return
    for name in arguments:
        if not name.lower().endswith(".csv") or not Path(name).is_file():
            continue
        with open(name, encoding="utf-8-sig", newline="") as stream:
            try:
                points = [(float(r["x"]), float(r["y"])) for r in csv.DictReader(stream)]
            except (KeyError, TypeError, ValueError):
                return  # The command reports the faulty column or row.
        if points and all(abs(x) <= 14.4 and abs(y) <= 7.7 for x, y in points):
            raise ValueError("These positions look like metres. Set the unit to m")


def link_pages(arguments: list[str]) -> None:
    """Point the menu at the public site when the other pages are not beside this one."""
    for path in map(Path, arguments):
        if path.suffix == ".html" and path.is_file() and not (path.parent / PAGES[0]).exists():
            text = path.read_text(encoding="utf-8")
            for page in PAGES:
                text = text.replace(f'href="{page}"', f'href="{SITE}{page}"')
            path.write_text(text, encoding="utf-8")


def run(name: str) -> Any:
    arguments = sys.argv[1:]
    module = importlib.import_module("rotate." + name)
    try:
        if name in ("batch", "screens.transfer"):
            check_units(arguments)
        result = module.main()
        if name in ("screens.unthrown", "screens.decision"):
            link_pages(arguments)
    except (OSError, ValueError) as error:
        raise SystemExit(f"second-look: {explain(error)}.") from None
    return result


batch = partial(run, "batch")
chains = partial(run, "screens.chains")
decide = partial(run, "screens.decision")
film = partial(run, "screens.film")
import_clip = partial(run, "screens.transfer")
outlet = partial(run, "screens.outlet")
replay = partial(run, "screens.unthrown")
resilience = partial(run, "screens.resilience")
review = partial(run, "screens.reliability")
window = partial(run, "screens.advantage")
