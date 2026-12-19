"""Check aggregate results, or verify an authorized local rebuild with --local."""

import argparse
import hashlib
import json
import platform
import subprocess

import numpy as np
from selective_study import paired
from window_data import GAMES, ROOT, WORK, load, save
from window_freeze import digest, freeze
from window_review import FIELDS, PACK, PAGE

REPORT = ROOT / "artifacts/validation/wl1.json"


def aggregate(folder):
    """Only cohort counts and fold metrics are included in the public report."""

    def source(name):
        return json.loads((folder / f"{name}.json").read_text())

    sweep = {}
    for name, row in source("sweep").items():
        sweep[name] = {
            k: row[k] for k in ("counts", "n", "events", "early", "common", "interruption_flips")
        }
        sweep[name]["brier"] = {k: v["brier"] for k, v in row["models"].items()}
    metrics = source("states")["metrics"]
    motion = source("motion")
    return dict(
        sweep=sweep,
        draws=source("draw_summary"),
        motion=dict(
            n=motion["n"],
            failures=motion["failures"],
            brier={k: v["brier"] for k, v in motion["scores"].items()},
        ),
        forecasts={
            k: {m: v[m] for m in ("folds", "precision", "average_precision", "intercept_slope")}
            for k, v in metrics.items()
        },
        supported_brier={k: v["brier"] for k, v in source("common").items()},
        value=source("value")["folds"],
        comparisons=source("comparisons"),
    )


def check_public(report):
    sweep = report["sweep"]
    if len(sweep) != 27 or any(sum(r["counts"].values()) != 692 for r in sweep.values()):
        raise ValueError("Unexpected sensitivity population")
    if not all(r["brier"]["history"] < r["brier"]["geometry"] for r in sweep.values()):
        raise ValueError("History sensitivity mismatch")
    counts = sweep["reference"]["counts"]
    if (counts["restored"], counts["continuous"], counts["empty"]) != (25, 453, 73):
        raise ValueError("Hidden interruption mismatch")
    for k in ("geometry", "history"):
        np.testing.assert_allclose(
            np.mean(report["forecasts"][k]["folds"]), sweep["reference"]["brier"][k]
        )
    folds = report["value"]
    if set(folds) != set(GAMES) or sum(r["n"] for r in folds.values()) != 2056:
        raise ValueError("Pass population mismatch")
    for name, new, old in (
        ("states", "conditional", "history"),
        ("value", "immediate", "immediate_mean"),
        ("value", "immediate", "immediate_ridge"),
        ("value", "value", "direct_ridge"),
    ):

        def errors(k, name=name):
            if name == "states":
                return np.array(report["forecasts"][k]["folds"])
            return np.array([folds[g][k] for g in GAMES])

        verify_close(paired(errors(new), errors(old)), report["comparisons"][f"{name}.{new}-{old}"])


def verify_close(a, b):
    if isinstance(a, dict):
        if a.keys() != b.keys():
            raise ValueError("Different metric keys")
        for k, v in a.items():
            verify_close(v, b[k])
    elif a is None:
        if b is not None:
            raise ValueError("Missing estimate")
    else:
        np.testing.assert_allclose(a, b, atol=1e-7, rtol=1e-6)


def read(name):
    return json.loads((WORK / f"{name}.json").read_text())


def verify():
    lock = digest(read("frozen"))
    if digest(freeze(load())) != lock:
        raise ValueError("Freeze mismatch")
    key = read("review/private-key")
    blank = read("review/blank")
    if (
        len(key) != 200
        or len(blank) != 200
        or set(key) != set(blank)
        or sum(r["sample"] == "random" for r in key.values()) != 150
        or any(any(a.values()) or set(a) != set(FIELDS + ["first"]) for a in blank.values())
    ):
        raise ValueError("Unexpected review template")
    page = (PACK / "review.html").read_text()
    body = page.split("const clips=")[1].split(", fields=")[0]
    clips = json.loads(body)
    if (
        len(clips) != 200
        or {c["id"] for c in clips} != set(key)
        or any(set(c) != {"id", "x"} or np.shape(c["x"]) != (16, 10, 2) for c in clips)
    ):
        raise ValueError("Review clip mismatch")
    if page != PAGE.replace("CLIPS", body).replace("FIELDS", json.dumps(FIELDS)):
        raise ValueError("Review page drift")
    subprocess.run(
        ["node", "--check"],
        input=page.split("<script>")[1].split("</script>")[0],
        text=True,
        check=True,
    )
    s = read("sweep")
    if len(s) != 27 or any(sum(r["counts"].values()) != 692 for r in s.values()):
        raise ValueError("Incomplete sweep")
    if read("states")["metrics"]["history"] != s["reference"]["models"]["history"]:
        raise ValueError("Baseline changed")
    if len(read("draws")) + read("draw_summary")["unsupported"] != 609:
        raise ValueError("Simulation support mismatch")
    comparisons = {}
    for name, new, old in [
        ("common", "scenarios", "history"),
        ("motion", "motion", "mean"),
        ("states", "conditional", "history"),
        ("value", "immediate", "immediate_mean"),
        ("value", "immediate", "immediate_ridge"),
        ("value", "value", "mean"),
        ("value", "value", "direct_ridge"),
    ]:
        obj = read(name)
        if name == "value":
            a, b = [np.array([obj["folds"][g][k] for g in GAMES]) for k in (new, old)]
        else:
            models = obj.get("metrics", obj.get("scores", obj))
            a, b = [np.array(models[k]["folds"]) for k in (new, old)]
        comparisons[f"{name}.{new}-{old}"] = paired(a, b)
    save("comparisons", comparisons)
    inputs = [
        *sorted((ROOT / "scripts").glob("window_*.py")),
        ROOT / "uv.lock",
        ROOT / "artifacts/manifests/aw1-inputs.json",
        ROOT / "tests/unit/test_window_lab.py",
        *[ROOT / "scripts" / f"{s}_study.py" for s in ("pass", "wait", "chain", "selective")],
        *[ROOT / "src/rotate/screens" / f"{s}.py" for s in ("outlet", "unthrown", "chains")],
    ]
    outputs = [
        p
        for p in sorted(WORK.rglob("*"))
        if p.is_file() and p.suffix in (".json", ".npz", ".html") and p.name != "receipt.json"
    ]
    save(
        "receipt",
        dict(
            base=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
            development=list(GAMES),
            evidence="exploratory; independent and external checks pending",
            python=platform.python_version(),
            machine=platform.machine(),
            numpy=np.__version__,
            freeze=lock,
            commands=[
                "uv run --locked python scripts/window_"
                + s
                + ".py"
                + (
                    " --build"
                    if s == "review"
                    else " --data DATA"
                    if s in ("data", "motion", "value")
                    else ""
                )
                for s in (
                    "data",
                    "sweep",
                    "draws",
                    "compare",
                    "motion",
                    "states",
                    "review",
                    "freeze",
                    "value",
                    "results",
                )
            ],
            hashes={
                str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in inputs + outputs
            },
        ),
    )
    verify_close(aggregate(WORK), json.loads(REPORT.read_text()))
    print("Local rebuild agrees with published aggregates")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true")
    check_public(json.loads(REPORT.read_text()))
    print("WL1 aggregate checks passed")
    if parser.parse_args().local:
        verify()
