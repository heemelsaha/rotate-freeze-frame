"""BR1. First-event forecasts from authorized WT1 games, using aggregate outputs only."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import race_model as m
from wait_study import GAMES, ROOT, clips, quality, read, wait

from rotate.screens.events import classify_picks
from rotate.screens.unthrown import estimate, mask, paths, positions

REPORT = ROOT / "artifacts/validation/br1.json"
MAN = ROOT / "artifacts/manifests/br1.json"


def cutoff(pick, d, stop, reason):
    if reason == "pass":
        return "pass"
    if reason in ("control", "tracking"):
        return reason
    if stop == pick.next_frame:
        return "next_event"
    if stop == d["chances"][0]["endFrame"] + 1:
        return "chance_end"
    if stop == pick.pick["frame"] + 76:
        return "cap"
    raise ValueError("Unknown stop")


def observe(seq, target, reason):
    e = estimate(positions(seq))
    ws, _ = paths(mask(e))
    if not ws:
        return None
    start = ws[0]["start"]
    w = max((a for a in ws if a["start"] == start), key=lambda a: quality(a, e, start)[:2])
    margin, score, gap = quality(w, e, start)
    j = "SABC".index(w["role"])
    features = [
        gap,
        float(e["flight"][start - 5, j]),
        float(e["pressure"][start - 5, j]),
        margin,
        score,
    ]
    if w["end"] is not None:
        time = w["end"] - start
        event = "expiry"
    else:
        time = len(seq) - start
        if reason == "pass":
            event = "same" if target == w["role"] else "different" if target else "unresolved"
        elif reason in ("chance_end", "next_event"):
            event = "other"
        else:
            time -= 1
            event = "censor"
    return dict(
        t=time,
        event=event,
        reason=reason,
        band=int(margin >= 0.6),
        features=features,
        state=wait(ws, e, len(seq), 15)["state"],
    )


def extract(root, g):
    events, frames, canon, _ = read(root, g)
    tables = defaultdict(lambda: defaultdict(list))
    for name in ("chances", "picks", "passes", "touches", "shots", "turnovers", "fouls"):
        for a in events[name]:
            tables[a["id" if name == "chances" else "chanceId"]][name].append(a)
    rows = []
    total = Counter()
    for d in tables.values():
        if not d["picks"]:
            continue
        flow = Counter()
        for seq, target, _, _ in clips(d, frames, canon, flow):
            item = min(classify_picks(d, 4), key=lambda a: a.pick["frame"])
            reason = next(k[9:] for k in flow if k.startswith("included_"))
            stop = cutoff(item, d, item.pick["frame"] + len(seq), reason)
            row = observe(seq, target, stop)
            if row:
                rows.append(row)
        total.update(flow)
    if total != json.loads((ROOT / "artifacts/validation/ac1.json").read_text())[g]["flow"]:
        raise ValueError("AC1 flow changed")
    wt = json.loads((ROOT / "artifacts/validation/wt1.json").read_text())["games"][g]["horizons"][
        "15"
    ]
    if Counter(r["state"] for r in rows) != Counter(
        {k: v for k, v in wt["states"].items() if k != "none"}
    ):
        raise ValueError("First opening mismatch")
    return rows


def classify(rows, h):
    full = np.array([m.endpoint(r, h) for r in rows], int)
    return np.array([-1, 0, 1, 2, 2, 2, 3])[full + 1]


def subset(games, band=None):
    return [[r for r in rows if band is None or r["band"] == band] for rows in games.values()]


def tables(groups):
    return np.stack([m.first_table(g) for g in groups])


def branches(groups):
    return np.stack([m.branch_counts(g) for g in groups])


def binloss(prob, y):
    return m.loss(np.column_stack((1 - prob, prob)), y.astype(int))


def fold(games, g):
    train = {k: v for k, v in games.items() if k != g}
    test = games[g]
    rows = sum(train.values(), [])
    counts = tables(list(train.values()))
    aj = m.collapse(m.aj(counts.sum(axis=0)))
    models = {}
    for k, pooled in [("hierarchical", False), ("pooled", True)]:
        models[k] = np.stack(
            [m.collapse(m.curve(tables(subset(train, z)), pooled=pooled)) for z in range(2)]
        )
    out = {}
    cal = []
    reliability = []
    for h in (5, 10, 15, 20, 25):
        lab = classify(test, h)
        valid = lab >= 0
        bands = np.array([r["band"] for r in test])[valid]
        y = lab[valid]
        probs = {k: v[bands, h - 1] for k, v in models.items()}
        probs["incidence"] = np.tile(aj[h - 1], (len(y), 1))
        if h == 15:
            a = classify(rows, h)
            x = np.array([r["features"] for r in rows])
            pred = m.ridge(x[a >= 0], a[a >= 0], np.array([r["features"] for r in test])[valid])
            probs["ridge"] = pred
            probs["band_ridge"] = m.ridge(
                np.array([[r["band"]] for r in rows])[a >= 0], a[a >= 0], bands[:, None]
            )
            for key in ("hierarchical", "ridge"):
                for i in range(4):
                    v = probs[key][:, i]
                    for b in range(5):
                        take = np.minimum(4, (v * 5).astype(int)) == b
                        if take.any():
                            reliability.append(
                                dict(
                                    model=key,
                                    outcome=i,
                                    bin=b,
                                    n=int(take.sum()),
                                    sum=v[take].sum(),
                                    observed=int((y[take] == i).sum()),
                                )
                            )
            for z in range(2):
                idx = bands == z
                cal.append(
                    dict(
                        n=int(idx.sum()),
                        expected=probs["hierarchical"][idx].sum(0),
                        observed=np.bincount(y[idx], minlength=4),
                    )
                )
        out[str(h)] = {k: m.loss(v, y) for k, v in probs.items()}
    c = branches(list(train.values()))
    alt = m.branches(c)
    sample = m.branch_counts(test)
    n = sample.sum()
    fresh = sample[3:].sum()
    second = {}
    for name, num, den, p in (
        ("replacement", fresh, n, alt[3]),
        ("improvement", sample[4], fresh, alt[5]),
    ):
        u = c[:, 3:].sum() if name == "replacement" else c[:, 4].sum()
        v = c.sum() if name == "replacement" else c[:, 3:].sum()
        second[name] = {
            k: binloss(np.full(den, t), np.arange(den) < num)
            for k, t in [("hierarchical", p), ("frequency", (u + 1) / (v + 2))]
        }
    return dict(
        n=len(test),
        metrics=out,
        calibration=cal,
        reliability=reliability,
        conditional=second,
        stop=Counter(r["reason"] for r in test),
        first=Counter(r["event"] for r in test),
        censored=Counter(r["reason"] for r in test if r["event"] == "censor"),
        replacements=sample,
    )


def comparison(records):
    rows = [r for r in records if r["hierarchical"] is not None]
    result = {}
    for method in rows[0]:
        result[method] = {}
        for metric in ("log", "brier"):
            x = np.array([r[method][metric] for r in rows])
            delta = np.array([r["hierarchical"][metric] for r in rows]) - x
            omission = (delta.sum() - delta) / (len(rows) - 1)
            result[method][metric] = dict(
                mean=x.mean(),
                difference=delta.mean(),
                wins=int((delta < 0).sum()),
                omit=[min(omission), max(omission)],
            )
    return dict(games=len(rows), scores=result)


def interval(samples):
    return np.quantile(samples, [0.025, 0.975], axis=0)


def summarize(groups, rng):
    table = tables(groups)
    pooled = table.sum(axis=0)
    curve = m.curve(table)
    num = 12000
    ix = np.arange(4, 25, 5)
    forecasts = m.curve(table, num=num, rng=rng)[:, ix]
    counts = branches(groups)
    point = m.branches(counts)
    cond = m.branches(counts, num=num, rng=rng)
    alt = m.curve(table, (1, 24, m.EXIT[2]))
    refined = m.curve(table, size=384)
    spread = m.curve(table, (1, 49, (50,)))
    tight = m.curve(table, (1, 49, (1250,)))
    return dict(
        n=sum(map(len, groups)),
        risk=pooled,
        incidence=m.aj(pooled)[ix],
        mean=curve[ix],
        bounds=interval(forecasts),
        branches=counts.sum(0),
        conditional=point,
        conditional_bounds=interval(cond),
        sensitivity=dict(
            exit_prior=alt[14],
            weak_pool=spread[14],
            strong_pool=tight[14],
            branch_prior=m.branches(counts, (0.5, 0.5, m.BRANCH[2])),
            resolution_error=max(
                abs(curve - refined).max(), abs(point - m.branches(counts, size=384)).max()
            ),
            draw_error=max(
                abs(curve[ix] - forecasts.mean(0)).max(), abs(point - cond.mean(0)).max()
            ),
        ),
    )


def predictive(groups, rng):
    # Compare first-exit count dispersion with replicated groups of equal exposure.
    tables0 = tables(groups)
    out = []
    lo = 0
    for hi in m.CUTS:
        block = tables0[:, lo:hi].sum(1)
        n = block.sum(1)
        y = n - block[:, 0]

        def simulate(panel, n=n):
            mu, k, w = panel
            i = rng.choice(len(mu), 4000, p=w)
            a = mu[i, None] * k[i, None]
            p = rng.beta(a, k[i, None] - a, size=(len(i), len(n)))
            samples = rng.binomial(n, p)
            return dict(total=interval(samples.sum(1)), sd=interval((samples / n).std(1)))

        out.append(
            dict(
                end=hi,
                exits=y.sum(),
                sd=(y / n).std(),
                prior=simulate(m.grid([0], [0])),
                posterior=simulate(m.grid(y, n)),
            )
        )
        lo = hi
    return out


def plain(v):
    if isinstance(v, np.ndarray):
        return plain(v.tolist())
    if isinstance(v, np.generic):
        return plain(v.item())
    if isinstance(v, dict):
        return {k: plain(a) for k, a in v.items()}
    if isinstance(v, (list, tuple)):
        return [plain(a) for a in v]
    return round(v, 9) if isinstance(v, float) else v


def run(games):
    rng = np.random.default_rng(m.SEED)
    folds = {g: fold(games, g) for g in games}
    summary = {
        str(h): comparison([f["metrics"][str(h)] for f in folds.values()])
        for h in (5, 10, 15, 20, 25)
    }
    passed = all(
        a["log"]["wins"] >= 5 and a["log"]["difference"] < 0 and a["brier"]["difference"] < 0
        for k, a in summary["15"]["scores"].items()
        if k not in ("hierarchical", "band_ridge")
    )
    for k in ("replacement", "improvement"):
        summary[k] = comparison([f["conditional"][k] for f in folds.values()])
    groups = {
        k: summarize(subset(games, z), rng) for k, z in [("all", None), ("short", 0), ("long", 1)]
    }
    records = sum(games.values(), [])
    y = classify(records, 15)
    fit = m.coefficients(np.array([r["features"] for r in records])[y >= 0], y[y >= 0])
    return plain(
        dict(
            fit=fit,
            groups=groups,
            folds=folds,
            summary=summary,
            passes=passed,
            checks=predictive(list(games.values()), rng),
        )
    )


FILES = (
    "scripts/race_model.py",
    "scripts/race_study.py",
    "docs/experiment_contracts/BR1.md",
    "artifacts/manifests/wt1.json",
    "artifacts/validation/br1.json",
)


def fingerprints():
    return {k: hashlib.sha256((ROOT / k).read_bytes()).hexdigest() for k in FILES}


def verify(d):
    if set(d["folds"]) != set(GAMES) or sum(r["n"] for r in d["folds"].values()) != 664:
        raise ValueError("Cohort changed")
    groups = d["groups"]
    for field in ("risk", "branches"):
        if not np.array_equal(
            np.array(groups["short"][field]) + groups["long"][field], groups["all"][field]
        ):
            raise ValueError("Band mismatch")
    for v in groups.values():
        arr = np.array(v["mean"])
        if (
            not np.allclose(arr.sum(1), 1)
            or arr.min() < 0
            or np.any(np.diff(arr[:, 0]) > 0)
            or np.any(np.diff(arr[:, 1:], axis=0) < 0)
            or not np.allclose(m.aj(np.array(v["risk"]))[4::5], v["incidence"])
        ):
            raise ValueError("Event probabilities invalid")
        if not np.isclose(sum(v["conditional"][:4]), 1) or not np.isclose(
            v["conditional"][3] * v["conditional"][5], v["conditional"][4]
        ):
            raise ValueError("Invalid branch probabilities")
        if v["sensitivity"]["resolution_error"] > 1e-5 or v["sensitivity"]["draw_error"] > 0.02:
            raise ValueError("Integration mismatch")
    if groups["all"]["branches"] != [10, 33, 73, 14, 6]:
        raise ValueError("WT1 denominator drift")
    for f in d["folds"].values():
        if sum(f["first"].values()) != f["n"] or sum(f["stop"].values()) != f["n"]:
            raise ValueError("Event flow mismatch")
        for k in ("hierarchical", "ridge"):
            if (
                sum(a["n"] for a in f["reliability"] if a["model"] == k)
                != 4 * f["metrics"]["15"][k]["n"]
            ):
                raise ValueError("Missing calibration")


def check():
    from wait_study import check as parent

    parent()
    if fingerprints() != json.loads(MAN.read_text())["sha256"]:
        raise ValueError("BR1 file drift")
    d = json.loads(REPORT.read_text())
    verify(d)
    return d


def forecast(clip, d):
    from rotate.screens.unthrown import review

    a = review(clip)
    if not a["windows"]:
        return dict(id=clip.id, status="No confirmed opening")
    t = a["windows"][0]["start"]
    first = observe(a["frames"][: t + 1], None, "cap")
    band = "long" if first["band"] else "short"
    probabilities = m.predict(d["fit"], [first["features"]])[0]
    return plain(
        dict(
            id=clip.id,
            frame=t,
            band=band,
            ridge_600ms=dict(
                zip(["active", "expiry", "pass", "other"], probabilities, strict=True)
            ),
            bayesian_group_600ms=dict(zip(m.EVENTS, d["groups"][band]["mean"][2], strict=True)),
        )
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    modes = p.add_mutually_exclusive_group()
    modes.add_argument("--data", type=Path)
    modes.add_argument("--clips", type=Path)
    args = p.parse_args()
    if args.data:
        from wait_study import check as parent

        parent()
        d = run({g: extract(args.data, g) for g in GAMES})
        verify(d)
        if REPORT.exists():

            def same(a, b):
                if isinstance(a, dict):
                    return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
                if isinstance(a, list):
                    return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b, strict=True))
                if isinstance(a, float):
                    return abs(a - b) <= 1e-7
                return a == b

            if not same(d, check()):
                raise ValueError("Recomputed results differ")
        result = d
    elif args.clips:
        from rotate.screens.film import Screen

        d = check()
        result = [forecast(Screen.model_validate(r), d) for r in json.loads(args.clips.read_text())]
    else:
        result = check()["summary"]["15"]
    print(json.dumps(result, indent=2, allow_nan=False))
