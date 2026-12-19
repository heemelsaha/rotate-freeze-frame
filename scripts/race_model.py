"""Small hierarchical probability trees and discrete competing risks, NumPy only."""

import numpy as np

CUTS = (2, 5, 10, 15, 20, 25)
EVENTS = ("active", "expiry", "same", "different", "unresolved", "other")
STATES = ("reopen", "existing", "empty", "fresh")
EXIT = (1, 49, (50, 250, 1250))
BRANCH = (1, 1, (5, 25, 125))
SEED = 20261219


def rising(x, k):
    """Log rising factorial at an array of counts, including zero."""
    table = np.zeros((len(x), int(k.max()) + 1))
    table[:, 1:] = np.log(x[:, None] + np.arange(k.max())).cumsum(axis=1)
    return table[:, k].sum(axis=1)


def grid(y, n, prior=EXIT, size=192):
    """Integrate latent game probabilities out, then quadrature in asin(sqrt(mu))."""
    y, n = np.asarray(y), np.asarray(n)
    a, b, scales = prior
    if (
        n.ndim != 1
        or n.shape != y.shape
        or not len(n)
        or min(a, b, *scales) <= 0
        or y.dtype.kind not in "iu"
        or n.dtype.kind not in "iu"
        or np.any(y < 0)
        or np.any(y > n)
        or size < 16
    ):
        raise ValueError("Invalid binomial panel")
    mu = np.sin((np.arange(size) + 0.5) * np.pi / (2 * size)) ** 2
    mu, k = np.meshgrid(mu, np.asarray(scales, dtype=float))
    mu, k = mu.ravel(), k.ravel()
    logp = (a - 0.5) * np.log(mu) + (b - 0.5) * np.log1p(-mu)
    logp += rising(mu * k, y) + rising((1 - mu) * k, n - y) - rising(k, n)
    p = np.exp(logp - logp.max())
    return mu, k, p / p.sum()


def draws(panel, rng, num):
    mu, k, p = panel
    i = rng.choice(len(p), num, p=p)
    return rng.beta(mu[i] * k[i], (1 - mu[i]) * k[i])


def moments(panel, length):
    """E[(1-p)^j] for a single new game. Reuse p within a time band."""
    mu, k, w = panel
    t = np.arange(length)
    ratios = ((1 - mu[:, None]) * k[:, None] + t) / (k[:, None] + t)
    return w @ ratios.cumprod(axis=1)


def endpoint(r, h):
    if r["event"] == "censor":
        return -1 if r["t"] < h else 0
    return EVENTS.index(r["event"]) if r["t"] <= h else 0


def first_table(rows):
    """Columns are event-free observed steps and five absorbing causes."""
    out = np.zeros((25, 6), dtype=int)
    for r in rows:
        t = r["t"]
        if t < 0 or (r["event"] != "censor" and t < 1) or (r["event"] == "expiry" and t < 3):
            raise ValueError("Impossible event time")
        if r["event"] == "censor":
            out[:t, 0] += 1
        else:
            out[: t - 1, 0] += 1
            if t <= 25:
                out[t - 1, EVENTS.index(r["event"])] += 1
    return out


def aj(table):
    """Aalen-Johansen for a single transient state."""
    risk = table.sum(axis=1)
    if np.any(risk == 0):
        raise ValueError("Empty risk set")
    one = table / risk[:, None]
    s = np.cumprod(one[:, 0])
    return np.column_stack((s, (np.r_[1, s[:-1]][:, None] * one[:, 1:]).cumsum(axis=0)))


def curve(tables, prior=EXIT, size=192, num=0, rng=None, pooled=False):
    """Predict the mean path analytically, or draw new-game probability paths."""
    if num and (rng is None or pooled):
        raise ValueError("Need seeded hierarchical draws")
    a, b, _ = prior

    def shares(v):
        alpha = v + 0.5
        return rng.dirichlet(alpha, num) if num else (alpha / alpha.sum())[None, :]

    dest = shares(tables[:, :, 2:5].sum(axis=(0, 1)))
    s = np.ones(num or 1)
    cif = np.zeros((len(s), 5))
    result = []
    lo = 0
    for hi in CUTS:
        block = tables[:, lo:hi].sum(axis=1)
        y = block[:, 1:].sum(axis=1)
        n = block.sum(axis=1)
        if pooled:
            t = np.arange(hi - lo)
            stay = ((b + (n - y).sum() + t) / (a + b + n.sum() + t)).cumprod()[None, :]
        else:
            panel = grid(y, n, prior, size)
            if num:
                stay = (1 - draws(panel, rng, num)[:, None]) ** np.arange(1, hi - lo + 1)
            else:
                stay = moments(panel, hi - lo)[None, :]
        v = block.sum(axis=0)
        mix = np.array([v[1], sum(v[2:5]), v[5]])
        if not lo:
            if v[1]:
                raise ValueError("Too early for expiry")
            mix = np.column_stack((np.zeros(len(s)), shares(mix[1:])))
        else:
            mix = shares(mix)
        fractions = np.column_stack((mix[:, 0], mix[:, 1:2] * dest, mix[:, 2]))
        for col in stay.T:
            result.append(np.column_stack((s * col, cif + (s * (1 - col))[:, None] * fractions)))
        s = result[-1][:, 0]
        cif = result[-1][:, 1:]
        lo = hi
    out = np.stack(result, axis=1)
    return out if num else out[0]


def branch_counts(rows):
    """Unconditional counts within fully observed expiries only."""
    return np.array(
        [
            sum(r["state"] in group for r in rows)
            for group in (
                ("reopen",),
                ("existing",),
                ("empty", "multiple"),
                ("other",),
                ("better",),
            )
        ]
    )


def branches(counts, prior=BRANCH, size=192, num=0, rng=None):
    """Conditional tree. Fresh first, gain given fresh, then remaining alternatives."""
    total = counts.sum(axis=1)
    fresh = counts[:, 3:].sum(axis=1)
    remaining = total - fresh

    def node(y, n):
        panel = grid(y, n, prior, size)
        return draws(panel, rng, num) if num else np.array([panel[0] @ panel[2]])

    f = node(fresh, total)
    gain = node(counts[:, 4], fresh)
    reopen = node(counts[:, 0], remaining)
    existing = node(counts[:, 1], remaining - counts[:, 0])
    rest = (1 - f) * (1 - reopen)
    result = np.column_stack(
        ((1 - f) * reopen, rest * existing, rest * (1 - existing), f, f * gain, gain)
    )
    return result if num else result[0]


def collapse(p):
    return np.column_stack((p[:, 0], p[:, 1], p[:, 2:5].sum(axis=1), p[:, 5]))


def loss(probs, labels):
    if not len(labels):
        return None
    if np.any(probs < 0) or not np.allclose(probs.sum(axis=1), 1) or min(labels) < 0:
        raise ValueError("Invalid predictions or censored score")
    y = np.eye(probs.shape[1])[labels]
    return dict(
        n=len(y),
        log=float(-np.log(np.maximum(1e-12, (probs * y).sum(1))).mean()),
        brier=float(((probs - y) ** 2).sum(1).mean()),
    )


def coefficients(x, y, penalty=10.0):
    """Four-category softmax. Symmetric half counts regularize the intercept."""
    scale = x.std(0)
    scale[scale < 1e-9] = 1

    def design(a):
        return np.column_stack((np.ones(len(a)), (a - x.mean(0)) / scale))

    z = design(x)
    z = np.vstack((z, np.eye(z.shape[1])[0]))
    target = np.vstack((np.eye(4)[y], np.full(4, 0.5)))
    w = target.sum(1)

    def softmax(a):
        v = np.exp(a - a.max(axis=1, keepdims=True))
        return v / v.sum(1, keepdims=True)

    beta = np.zeros((z.shape[1], 4))
    step = 1 / (0.5 * np.linalg.norm(z * np.sqrt(w[:, None]), 2) ** 2 + penalty)
    for _ in range(10000):
        grad = z.T @ (w[:, None] * softmax(z @ beta) - target)
        grad[1:] += penalty * beta[1:]
        if np.max(np.abs(grad)) < 1e-7:
            return dict(center=x.mean(0), scale=scale, beta=beta)
        beta -= step * grad
    raise ArithmeticError("Ridge fit failed to converge")


def predict(fit, x):
    z = (np.asarray(x) - fit["center"]) / fit["scale"]
    if z.ndim != 2 or not np.isfinite(z).all():
        raise ValueError("Need finite rows")
    logits = np.column_stack((np.ones(len(z)), z)) @ fit["beta"]
    v = np.exp(logits - logits.max(axis=1, keepdims=True))
    return v / v.sum(axis=1, keepdims=True)


def ridge(x, y, test):
    return predict(coefficients(x, y), test)
