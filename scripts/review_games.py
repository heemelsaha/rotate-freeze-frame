"""Read only the explicitly supplied 25 Hz game folders. Print aggregate counts."""

import argparse
import json
from pathlib import Path
from rotate.review import review

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("directories", type=Path, nargs="+")
parser.add_argument("--check-pilot", action="store_true")
args = parser.parse_args()
result = review(args.directories)
if args.check_pilot:
    ref = json.loads(
        (Path(__file__).resolve().parents[1] / "help-results.json").read_text()
    )
    if result["exposure"] != {"114243": ref}:
        raise SystemExit("Pilot mismatch")
print(json.dumps(result, indent=2, allow_nan=False))
