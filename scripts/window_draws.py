"""Phase 2. Joint scenario frequencies on fixed prefixes, in feet and seconds."""

import numpy as np
from window_data import load, save
from window_sweep import observe

from rotate.screens.unthrown import estimate, mask


def simulate(x, errors, seed, draws=100, rho=0.98):
    if errors.shape != (len(x), 10) or len(x) < 8 or not 0 <= rho <= 1 or draws < 5 or draws % 5:
        raise ValueError("Need aligned prefixes and balanced speed scenarios")
    valid = np.isfinite(errors) & (errors >= 0)
    if not valid.all():
        return None
    rng = np.random.default_rng(seed)
    noise = rng.normal(size=(draws, *x.shape))
    for i in range(1, len(x)):
        noise[:, i] = rho * noise[:, i - 1] + np.sqrt(1 - rho**2) * noise[:, i]
    sims = x + noise * errors[..., None] / np.sqrt(2 * np.log(10))
    # Scenario parameters stay fixed within a trajectory. Each receiver has a release time.
    release = rng.triangular(0.5, 0.8, 1.1, size=(draws, 1, 4))
    groups = []
    for i, part in enumerate(np.split(sims, 5)):
        e = estimate(part, speed=53 * (0.8 + 0.1 * i))
        e["margin"] = e["pressure"] - e["flight"] - np.split(release, 5)[i]
        groups.append(mask(e))
    ok = np.concatenate(groups)
    live = np.zeros((draws, 4), bool)
    joint = []
    for t in range(2, ok.shape[1]):
        run = ok[:, t - 2 : t + 1]
        live = (live | run.all(1)) & run.any(1)
        joint.append(live)
    a = np.stack(joint, axis=1)
    return dict(
        receiver=a.mean(0),
        any=a.any(-1).mean(0),
        none=(~a.any(-1)).mean(0),
        all_frames=a.any(-1).all(1).mean(),
    )


def main():
    cases = {}
    missing = 0
    for r in load():
        a = observe(r)
        if "y" not in a:
            continue
        n = a["start"] + 6
        if n > len(r["err"]):
            missing += 1
            continue
        draws = simulate(r["x"][:n], r["err"][:n], int(r["key"][:12], 16))
        if draws is None:
            missing += 1
            continue
        cases[r["key"]] = draws
    save("draws", cases)
    p = np.array([d["any"][-1] for d in cases.values()])
    summary = dict(
        supported=len(p),
        unsupported=missing,
        below_half=int((p < 0.5).sum()),
        quantiles=np.quantile(p, [0.1, 0.5, 0.9]).tolist(),
    )
    print(summary)
    save("draw_summary", summary)


if __name__ == "__main__":
    main()
