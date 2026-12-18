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
