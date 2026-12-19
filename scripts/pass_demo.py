"""Add an invented moving-lane contrast to the AC1 examples."""

import json
from copy import deepcopy
from pathlib import Path

from chain_demo import demo

if __name__ == "__main__":
    examples = list(demo())
    clip = deepcopy(examples[-1])
    clip["id"] = "Cutoff"
    for i, f in enumerate(clip["frames"]):
        f["a"] = [-42, 11]
        f["b"] = [-36 + min(10, i * 0.32), 10]
        f["B"] = [-13, 20]
    examples.append(clip)
    (Path(__file__).resolve().parents[1] / "docs/study_b/pass-demo.json").write_text(
        json.dumps(examples, separators=(",", ":")) + "\n"
    )
