"""Generate a self-contained comparison of the 27 saved WL1 specifications."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def render():
    data = json.loads((ROOT / "artifacts/validation/wl1.json").read_text())
    payload = {k: data[k] for k in ("sweep", "comparisons")}
    return (
        (ROOT / "scripts/window_explorer.html")
        .read_text()
        .replace(
            "/*REPORT*/null",
            json.dumps(payload, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c"),
        )
    )


if __name__ == "__main__":
    (ROOT / "docs/sensitivity.html").write_text(render())
