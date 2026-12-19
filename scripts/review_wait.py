"""Private WT1 packet and paired reviewer analysis. No judgements supplied."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from statistics import mean

from rotate.screens.decision import example, write_page
from rotate.screens.film import ROLES, Screen


def packet(folder, rows, queues):
    keys = {k for order in queues.values() for k in order}
    group = sorted(
        (r for r in rows if r["key"] in keys),
        key=lambda r: hashlib.sha256(("shuffle" + r["key"]).encode()).digest(),
    )
    if len(group) != len(keys):
        raise ValueError("Missing or duplicate clip")
    clips = []
    membership = {}
    for i, r in enumerate(group, 1):
        # Reflect the long axis to match the left-court renderer.
        x = r["x"].copy()
        if x[0, :, 0].max() > 0:
            x[:, :, 0] *= -1
        frames = [dict(zip(ROLES, f.tolist(), strict=True)) for f in x]
        name = f"P{i:03}"
        clips.append(example(Screen.model_validate(dict(id=name, frames=frames)), 25, r["target"]))
        membership[name] = [k for k, v in queues.items() if r["key"] in v]
    predicted = {
        a["id"]: [
            w["role"]
            for w in a["windows"]
            if w["start"] <= 25 and (w["end"] is None or w["end"] > 25)
        ]
        for a in clips
    }
    code = hashlib.sha256(
        json.dumps(
            ["WT1-v2", membership, [a["frames"][:26] for a in clips]], sort_keys=True
        ).encode()
    ).hexdigest()
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    write_page(folder / "review.html", clips, "blind", code)
    write_page(folder / "debrief.html", clips, "private")
    (folder / "key.json").write_text(
        json.dumps(dict(packet=code, queues=membership, predicted=predicted))
    )


def agreement(a, b):
    if not a or len(a) != len(b):
        raise ValueError("Need matched answers")
    p = mean(i == j for i, j in zip(a, b, strict=True))
    ca, cb = Counter(a), Counter(b)
    chance = sum(ca[k] * cb[k] for k in ca) / len(a) ** 2
    return dict(n=len(a), raw=p, kappa=None if chance == 1 else (p - chance) / (1 - chance))


def compare(key, first, second):
    cases = key["queues"]
    for form in [first, second]:
        if form["packet"] != key["packet"] or set(form["answers"]) != set(cases):
            raise ValueError("Incomplete or wrong packet")
        for r in form["answers"].values():
            if set(r.get("open", {})) != set("SABC") or any(
                v not in ("Yes", "No", "Unsure") for v in r["open"].values()
            ):
                raise ValueError("Need four receiver labels")
            if r["action"] not in ("S", "A", "B", "C", "Hold", "Unsure") or r["useful"] not in (
                "Yes",
                "No",
                "Unsure",
            ):
                raise ValueError("Unexpected label")
    a, b = first["answers"], second["answers"]
    stats = {
        k: agreement([a[i][k] for i in cases], [b[i][k] for i in cases])
        for k in ("action", "useful")
    }
    if set(key["predicted"]) != set(cases):
        raise ValueError("Missing opening predictions")
    pairs = [
        (a[i]["open"][role], b[i]["open"][role], role in key["predicted"][i])
        for i in cases
        for role in "SABC"
    ]
    stats["open"] = agreement([v[0] for v in pairs], [v[1] for v in pairs])
    matrix = Counter()
    for x, y, flag in pairs:
        if "Unsure" in (x, y):
            matrix["uncertain"] += 1
        elif x != y:
            matrix["disagree"] += 1
        else:
            matrix[
                ("open" if x == "Yes" else "closed") + ("_flagged" if flag else "_unflagged")
            ] += 1
    stats["model_vs_consensus"] = dict(matrix)
    for k in sorted(set().union(*cases.values())):
        ids = [i for i, v in cases.items() if k in v]
        stats[k] = dict(
            n=len(ids),
            both=sum(a[i]["useful"] == b[i]["useful"] == "Yes" for i in ids),
            votes=[dict(Counter(x[i]["useful"] for i in ids)) for x in (a, b)],
        )
    return stats


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("files", type=Path, nargs=3, metavar="JSON")
    p.add_argument(
        "--independent",
        action="store_true",
        help="Attest to separate eligible reviewers and locked first responses",
    )
    a = p.parse_args()
    if not a.independent or a.files[1].samefile(a.files[2]):
        p.error("Require two independent response files and attestation")
    print(json.dumps(compare(*(json.loads(f.read_text()) for f in a.files)), indent=2))
