"""Uplift evaluation: Qini curves, targeting capture, calibration, and profit helpers.

Most functions accept optional weights `w` (e.g. inverse propensity weights).
These correct for treatment ratios that vary with user characteristics,
which matters in this dataset because it pools several experiments.
"""

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Qini curves and model-comparison metrics
# ---------------------------------------------------------------------------

def qini_curve(score, t, y, w=None, n_points=100):
    """Qini curve: users sorted by score (highest first).
    At each cutoff, incremental outcomes = treated outcomes
    - control outcomes rescaled to the treated group size.
    Returns (fraction targeted, incremental outcomes)."""
    if w is None:
        w = np.ones(len(t))
    order = np.argsort(-score, kind="stable")
    t, y, w = t[order].astype(float), y[order].astype(float), w[order]

    n_t = np.cumsum(w * t)
    n_c = np.cumsum(w * (1 - t))
    y_t = np.cumsum(w * y * t)
    y_c = np.cumsum(w * y * (1 - t))

    ratio = np.divide(n_t, n_c, out=np.zeros(len(t)), where=n_c > 0)
    qini = y_t - y_c * ratio

    idx  = np.linspace(0, len(t) - 1, n_points).astype(int)
    frac = (idx + 1) / len(t)
    return np.r_[0.0, frac], np.r_[0.0, qini[idx]]


def qini_gain(score, t, y, w=None):
    """Area between the model's Qini curve and the random-targeting line,
    relative to the area under the random line. 0 = no better than random."""
    frac, q = qini_curve(score, t, y, w=w, n_points=1000)
    random_line = frac * q[-1]
    area_model  = np.trapezoid(q, frac)
    area_random = np.trapezoid(random_line, frac)
    return (area_model - area_random) / abs(area_random)


def capture_at_k(score, t, y, w=None, ks=(0.1, 0.2, 0.3, 0.5)):
    """Share of all incremental outcomes captured by targeting the top k%.
    Can exceed 100% if the excluded users include negative responders."""
    frac, q = qini_curve(score, t, y, w=w, n_points=1000)
    total = q[-1]
    return {f"capture_top_{int(k*100)}pct": np.interp(k, frac, q) / total for k in ks}


def uplift_by_bin(score, t, y, n_bins=10):
    """Actual treated-minus-control rate within each score bin (bin 1 = top scores)."""
    df = pd.DataFrame({"score": score, "t": t, "y": y})
    df["bin"] = pd.qcut(df.score.rank(method="first", ascending=False),
                        n_bins, labels=range(1, n_bins + 1))
    g = df.groupby("bin", observed=True)
    out = pd.DataFrame({
        "n":            g.size(),
        "mean_score":   g.score.mean(),
        "rate_treated": g.apply(lambda d: d.y[d.t == 1].mean()),
        "rate_control": g.apply(lambda d: d.y[d.t == 0].mean()),
        "n_control":    g.apply(lambda d: (d.t == 0).sum()),
    })
    out["actual_uplift"] = out.rate_treated - out.rate_control
    out["actual_uplift_se"] = np.sqrt(
        out.rate_treated * (1 - out.rate_treated) / (out.n - out.n_control)
        + out.rate_control * (1 - out.rate_control) / out.n_control
    )
    return out


# ---------------------------------------------------------------------------
# Bootstrap confidence intervals
# ---------------------------------------------------------------------------

def _qini_gain_sorted(t_sorted, y_sorted, w):
    """Qini gain for data already sorted by score, with per-row weights."""
    n_t = np.cumsum(w * t_sorted)
    n_c = np.cumsum(w * (1 - t_sorted))
    y_t = np.cumsum(w * y_sorted * t_sorted)
    y_c = np.cumsum(w * y_sorted * (1 - t_sorted))

    ratio = np.divide(n_t, n_c, out=np.zeros_like(n_t), where=n_c > 0)
    q = np.r_[0.0, y_t - y_c * ratio]
    frac = np.r_[0.0, np.cumsum(w) / w.sum()]

    area_model  = np.trapezoid(q, frac)
    area_random = q[-1] / 2          # area under the straight line to the endpoint
    return (area_model - area_random) / abs(area_random)


def bootstrap_qini(scores, t, y, ipw=None, n_boot=100, seed=42):
    """Poisson bootstrap of Qini gain for several models at once.
    Each replicate multiplies the (optional) IPW weights by Poisson(1) draws.
    The same draws are used for every model, so differences are paired."""
    rng = np.random.default_rng(seed)
    t = t.astype(float)
    y = y.astype(float)
    base_w = np.ones(len(t)) if ipw is None else ipw.astype(float)

    orders = {name: np.argsort(-s, kind="stable") for name, s in scores.items()}
    results = {name: [] for name in scores}

    for _ in range(n_boot):
        w = rng.poisson(1.0, size=len(t)) * base_w
        for name, order in orders.items():
            results[name].append(_qini_gain_sorted(t[order], y[order], w[order]))

    return pd.DataFrame(results)


# ---------------------------------------------------------------------------
# Profit / decision helpers
# ---------------------------------------------------------------------------

def cumulative_uplift(score, t, y, w=None, n_points=1000):
    """Target users from highest score down. At each cutoff, estimate the
    incremental outcomes if EVERY user above the cutoff were treated."""
    if w is None:
        w = np.ones(len(t))
    order = np.argsort(-score, kind="stable")
    t, y, s, w = t[order].astype(float), y[order].astype(float), score[order], w[order]

    n   = np.arange(1, len(t) + 1)                 # actual users targeted (for cost)
    w_t = np.cumsum(w * t)
    w_c = np.cumsum(w * (1 - t))
    r_t = np.divide(np.cumsum(w * y * t),       w_t, out=np.zeros(len(t)), where=w_t > 0)
    r_c = np.divide(np.cumsum(w * y * (1 - t)), w_c, out=np.zeros(len(t)), where=w_c > 0)

    idx = np.linspace(0, len(t) - 1, n_points).astype(int)
    return pd.DataFrame({
        "frac_targeted":   (idx + 1) / len(t),
        "n_targeted":      n[idx],
        "incremental":     ((r_t - r_c) * n)[idx],
        "score_at_cutoff": s[idx],
    })


def incremental_in_mask(mask, t, y, w=None):
    """Estimated incremental outcomes if every user in `mask` were treated."""
    if w is None:
        w = np.ones(len(t))
    tt, yy, ww = t[mask], y[mask], w[mask]
    treated, control = tt == 1, tt == 0
    if treated.sum() == 0 or control.sum() == 0:
        return 0.0
    r_t = np.average(yy[treated], weights=ww[treated])
    r_c = np.average(yy[control], weights=ww[control])
    return (r_t - r_c) * mask.sum()