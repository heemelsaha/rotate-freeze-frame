"""Custodian entry point for a pre-authorized, separately pinned external test."""

import argparse
import json
from pathlib import Path

from window_freeze import digest, evaluate_external


def evaluate(frozen, lock, panel, pins, pin_lock):
    if digest(pins) != pin_lock:
        raise ValueError("The preregistered panel changed")
    return evaluate_external(frozen, lock, panel, pins)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("frozen", "panel", "pins"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--lock", required=True)
    p.add_argument("--pin-lock", required=True)
    args = p.parse_args()
    frozen = json.loads(args.frozen.read_text())
    pins = json.loads(args.pins.read_text())
    if digest(frozen) != args.lock or digest(pins) != args.pin_lock:
        p.error("Confirm the two recorded digests before reading the panel")
    result = evaluate(frozen, args.lock, json.loads(args.panel.read_text()), pins, args.pin_lock)
    print(json.dumps(result, allow_nan=False, indent=2))
