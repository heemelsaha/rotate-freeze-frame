"""Check the published aggregate counts without loading any game files."""

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def verify_timing(fz, cfg):
    common = fz["common"]
    n = common["n"]
    if (n, common["events"], common["games"]) != (906, 297, 10):
        raise ValueError("Review matched population")
    flow = fz["flow"]
    if flow["retained"] != n or flow["intersection"] - flow["boundary"] - flow["repeated"] != n:
        raise ValueError("Inconsistent FZ1 exclusions")
    values = common["values"]
    for i in (0, 3, 6, 9):
        if not math.isclose(values[i + 1] - values[i], values[i + 2], abs_tol=1e-12):
            raise ValueError("Incorrect movement contrast")
    for i in range(3):
        if not math.isclose(values[i + 6] - values[i], values[i + 9], abs_tol=1e-12):
            raise ValueError("Incorrect endpoint change")
    if len(fz["delete_game"]) != 10 or any("failed" in row for row in fz["delete_game"].values()):
        raise ValueError("Incomplete game deletions")
    for log, ratio in zip(
        [values[-1], *fz["intervals"][-1]], [fz["ratio"], *fz["ratio_interval"]], strict=True
    ):
        if not math.isclose(math.exp(log), ratio, rel_tol=1e-12):
            raise ValueError("Incorrect odds ratio")
    for margin in cfg["bands_ft"]:
        cell = fz["bands"][str(margin)]
        table = cell["from_to"]
        if str(margin) == "1" and table != [[244, 26, 21], [129, 66, 55], [47, 42, 276]]:
            raise ValueError("Recheck one-foot direction and close-call counts")
        changed = table[0][2] + table[2][0]
        unclear = sum(table[1]) + table[0][1] + table[2][1]
        if (
            sum(map(sum, table)) != n
            or changed != cell["flips"]
            or unclear != cell["unclear"]
            or not math.isclose(cell["share"], changed / n)
        ):
            raise ValueError("Inconsistent transition counts")


if __name__ == "__main__":
    data = json.loads((ROOT / "results.json").read_text())
    verify_timing(data, json.loads((ROOT / "configs/evaluation/fz1.json").read_text()))
    assert data["bands"]["1"]["flips"] == 68 and data["successful"] == 2000
    print("Aggregate checks passed for 68 of 906 screens")


def verify_seven(rows, report=None):
    metrics = ("input", "screens", "full_support", "changed", "reversals", "always_reversed")
    if len(rows) != 7 or [sum(r[k] for r in rows.values()) for k in metrics] != [
        1036, 604, 590, 103, 46, 30
    ]:
        raise ValueError("Timing or eligibility counts differ")
    settings = rows["114243"]["settings"]
    if set(settings) != ({f"{h}/{g}/25" for h in (1,2,3) for g in (1,2,3)} | {"2/2/22", "2/2/28"}):
        raise ValueError("Missing sensitivity settings")
    if report is not None and (set(rows) != set(report["timing"]["games"]) or set(rows) != set(report["exposure"])):
        raise ValueError("Wrong game set")
    for game, r in rows.items():
        if r["settings"].keys() != settings.keys():
            raise ValueError("Settings differ across games")
        if report is not None:
            t = report["timing"]["games"][game]
            e = report["exposure"][game]
            keys = ("selected", "flagged", "others", "unresolved")
            expected = {k: t[k] for k in ("screens", "full_support", "changed", "always_reversed")}
            expected.update(input=e["input"], reversals=t["results"].get("Reversal", 0),
                            settings={s: [h[k] for k in keys] for s, h in e["hc1"]["settings"].items()})
            if expected != r:
                raise ValueError(f"Reproduction differs for {game}")
    gaps = []
    for setting in settings:
        values = [r["settings"][setting] for r in rows.values()]
        if any(not (0 <= u <= f <= n and 0 <= o < 2*f) for n, f, o, u in values):
            raise ValueError("Check flag direction or counts")
        n, f, o, u = map(sum, zip(*values, strict=True))
        gaps.append(round(100*(f/n-o/(2*n)), 1))
        if setting == "2/2/25" and (n, f, o, u) != (371, 205, 197, 141):
            raise ValueError("Primary counts differ")
    if (min(gaps), max(gaps)) != (16.2, 32.6):
        raise ValueError("Sensitivity range differs")


if __name__ == "__main__":
    import sys

    verify_seven(json.loads((ROOT / "seven-games.json").read_text()),
                 json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else None)
    print("Seven games and 11 settings verified")
