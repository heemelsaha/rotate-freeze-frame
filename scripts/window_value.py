"""Phase 7. Exploratory observed pass value. No counterfactual labels."""

from collections import Counter, defaultdict

import numpy as np
from pass_study import fit, read
from window_data import GAMES, data_root, save
from window_motion import motion

from rotate.screens.unthrown import estimate


def options(x, clock):
    """Four target profiles computed before the pass. The clock is in seconds."""
    m = motion(x)
    e = estimate(x)
    now = x[-1, 1:5]
    rim = np.hypot(abs(now[:, 0]) - 41, now[:, 1])
    # Approximate location proxies, not a ruling about the eventual shot.
    three = (rim >= 22.15) | (abs(now[:, 1]) >= 21.65)
    return np.column_stack(
        [
            rim,
            three,
            e["gap"][-1],
            e["pressure"][-1],
            e["flight"][-1],
            e["score"][-1],
            m["seconds"].clip(-1, 1),
            m["valid"],
            np.full(4, clock),
            np.full(4, clock <= 5),
        ]
    )


def observed(game, root):
    events, frames, canon, _ = read(root, game)
    chances = {c["id"]: c for c in events["chances"]}
    shots = defaultdict(list)
    passes = defaultdict(list)
    for s in events["shots"]:
        shots[s["chanceId"]].append(s)
    for p in events["passes"]:
        passes[p["chanceId"]].append(p["startFrame"])
    rows = []
    skip = Counter()
    for p in events["passes"]:
        cid, t = p["chanceId"], p["startFrame"]
        c = chances[cid]
        if p["inbounds"] or p["backcourt"] or p["complete"] is None:
            skip["context_or_unknown"] += 1
            continue
        receiver = canon(p["receiverId"]) if p["complete"] else None
        h = canon(p["passerId"])
        off = set(map(canon, c["offPlayerIds"]))
        ids = [h, *sorted(off - {h}), *sorted(map(canon, c["defPlayerIds"]))]
        if len(ids) != 10 or len(set(ids)) != 10 or (p["complete"] and receiver not in ids[1:5]):
            skip["identities"] += 1
            continue
        if t - 6 < c["startFrame"] or p["shotClock"] is None or c["ptsScored"] is None:
            skip["boundary"] += 1
            continue
        span = [frames.get(i) for i in range(t - 6, t)]
        if any(
            f is None
            or f[0] != span[0][0]
            or abs(f[1] - span[0][1] - 40 * i) > 2
            or any(k not in f[2] for k in ids)
            for i, f in enumerate(span)
        ):
            skip["tracking"] += 1
            continue
        x = np.array([[f[2][k] for k in ids] for f in span], float)
        if (
            not np.isfinite(x).all()
            or (abs(x) > [46, 24.7]).any()
            or ((x[:, :, 0].min(1) < 0) & (x[:, :, 0].max(1) > 0)).any()
        ):
            skip["geometry"] += 1
            continue
        chosen = ids.index(receiver) - 1 if p["complete"] else -1
        # Destination identifies the action being evaluated. No outcomes enter options().
        profile = options(x, float(p["shotClock"]))
        nxt = min((v for v in passes[cid] if v > t), default=t + 51)
        shot = min(
            (s for s in shots[cid] if t < s["startFrame"] < min(nxt, t + 51)),
            key=lambda s: s["startFrame"],
            default=None,
        )
        direct = bool(
            p["complete"]
            and shot
            and canon(shot["shooterId"]) == receiver
            and shot["catchAndShoot"]
            and shot["outcome"] is not None
        )
        rows.append(
            dict(
                g=game,
                player=ids[1:5],
                chosen=chosen,
                x=profile,
                complete=int(p["complete"]),
                direct=int(direct),
                made=int(shot["outcome"]) if direct else 0,
                three=int(shot["three"]) if direct else 0,
                points=c["ptsScored"],
                turnover=int(bool(p["turnover"])),
            )
        )
    return rows, dict(skip)


def predict(x, train, y, binary=True):
    if not train.any():
        raise ValueError("No training support")
    a = x[train]
    z = (x - a.mean(0)) / np.maximum(a.std(0), 1e-6)
    if not binary:
        b = fit(z[train], y[train], 30)
        return (b[0] + z @ b[1:]).clip(0, 4)
    m = np.column_stack([np.ones(len(x)), z])
    a = m[train]
    b = np.zeros(m.shape[1])
    reg = np.diag([0.1] + [10.0] * z.shape[1])
    for _ in range(40):
        prob = 1 / (1 + np.exp(-(a @ b).clip(-30, 30)))
        delta = np.linalg.solve(
            a.T @ (a * (prob * (1 - prob))[:, None]) + reg, a.T @ (prob - y[train]) + reg @ b
        )
        b -= delta
        if abs(delta).max() < 1e-9:
            break
    return 1 / (1 + np.exp(-(m @ b).clip(-30, 30)))


def shooter_prior(g, player, direct, made, held):
    # Each training row excludes its own game as well as the outer held game.
    prior = np.zeros(len(player))
    for game in np.unique(g):
        use = (g != held) & (g != game) & (direct == 1)
        mu = (made[use].sum() + 1) / (use.sum() + 2)
        for k in np.unique(player[g == game]):
            group = use & (player == k)
            prior[(g == game) & (player == k)] = (made[group].sum() + 20 * mu) / (group.sum() + 20)
    return prior


def main():
    root = data_root()
    rows = []
    ledger = {}
    for game in GAMES:
        batch, ledger[game] = observed(game, root)
        rows.extend(batch)
    g, player, x, c, d, m, three, y, to = [
        np.array([row[k] for row in rows])
        for k in ("g", "player", "x", "complete", "direct", "made", "three", "points", "turnover")
    ]
    chosen = np.array([r["chosen"] for r in rows])
    receiver = (np.arange(4)[None, :] == chosen[:, None]).reshape(-1)
    games = g.repeat(4)
    folds = {}
    for game in GAMES:
        tr = g != game
        prior = shooter_prior(games, player.ravel(), d.repeat(4) * receiver, m.repeat(4), game)
        z = np.column_stack([x.reshape(-1, x.shape[-1]), prior])
        context = np.column_stack([x.mean(1), x.max(1), prior.reshape(-1, 4).mean(1)])
        complete = predict(context, tr, c)
        train = tr.repeat(4) & receiver
        # Marginalize over destinations, including when the actual pass failed.
        weights = predict(z, (tr & (c == 1)).repeat(4), receiver.astype(float)).reshape(-1, 4)
        weights /= weights.sum(1, keepdims=True)
        shot = predict(z, train, d.repeat(4))
        make = predict(z, train & (d.repeat(4) == 1), m.repeat(4))
        triple = predict(z, train & ((d * m).repeat(4) == 1), three.repeat(4))
        turnover = predict(context, tr, to)
        per_receiver = shot * make * (2 + triple)
        immediate = complete * (weights * per_receiver.reshape(-1, 4)).sum(1)
        cont = predict(z, train & (d.repeat(4) == 0), y.repeat(4), False)
        fail = predict(context, tr & (c == 0), y, False)
        residual = (y - d * m * (2 + three))[tr & (d == 1)].mean()
        future = ((1 - shot) * cont + shot * residual).reshape(-1, 4)
        value = immediate + complete * (weights * future).sum(1) + (1 - complete) * fail

        def loss(pred, actual, tr=tr):
            return np.mean((actual[~tr] - np.broadcast_to(pred, actual.shape)[~tr]) ** 2)

        target = d * m * (2 + three)
        folds[game] = dict(
            n=int((~tr).sum()),
            incomplete=int((1 - c[~tr]).sum()),
            catch_shots=int(d[~tr].sum()),
            completion=loss(complete, c),
            completion_mean=loss(c[tr].mean(), c),
            turnover=loss(turnover, to),
            turnover_mean=loss(to[tr].mean(), to),
            immediate=loss(immediate, target),
            immediate_ridge=loss(predict(context, tr, target, False), target),
            immediate_clock=loss(predict(context[:, 8:10], tr, target, False), target),
            immediate_mean=loss(target[tr].mean(), target),
            value=loss(value, y),
            direct_ridge=loss(predict(context, tr, y, False), y),
            mean=loss(y[tr].mean(), y),
        )
    summary = {
        k: np.mean([v[k] for v in folds.values()])
        for k in folds[game]
        if k not in ("n", "incomplete", "catch_shots")
    }
    print(len(rows), int(d.sum()), summary)
    save("value", dict(folds=folds, excluded=ledger, summary=summary))


if __name__ == "__main__":
    main()
