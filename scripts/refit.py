"""Run the published matched analysis with separately prepared, authorized measurements."""

import argparse
import json
from pathlib import Path

from rotate.screens.run import _numbers_differ
from rotate.statistics.freeze import analyze
from rotate.study import prepare

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "picks",
        type=Path,
        help="Authorized local export directory or prepared pick-level JSON",
    )
    args = parser.parse_args()
    ref = json.loads((ROOT / "results.json").read_text())
    config = json.loads((ROOT / "configs/evaluation/fz1.json").read_text())
    slopes = {t: row["slopes"] for t, row in ref["native"].items()}
    rows = (
        prepare(args.picks)
        if args.picks.is_dir()
        else json.loads(args.picks.read_text())
    )
    result = analyze(rows, config, {"sensitivity": {"fits": slopes}})
    if _numbers_differ(json.loads(json.dumps(result)), ref, 1e-6):
        raise SystemExit("Aggregate results differ from the published study")
    print("Matched the archived aggregate results within 1e-6")


if __name__ == "__main__":
    main()
