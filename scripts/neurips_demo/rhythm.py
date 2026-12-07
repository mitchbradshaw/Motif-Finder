"""A train's rhythm, for the NeurIPS demo's Library (7 Dec): do its drops come in two kinds, and does one kind follow
the other more often than a shuffled order would?

The question comes from the 23 Nov drop analysis: lion's mane CH14's train is thin and wide drops that alternate. Here
any train of at least MIN_DROPS drops is asked the same thing, the same way, so a visitor can compare trains.

- Two kinds: two groups by log width (2-means). They count as two kinds only when the groups' typical widths differ at
  least RATIO-fold and the groups are cleanly apart (Ashman's D >= D_MIN). An ordinary spread split in two can look
  separated by D alone; the ratio keeps it one kind.
- What follows what: counts of thin->thin, thin->wide, wide->thin, wide->wide against the shuffled-order expectation
  n_a (n_b - [a = b]) / n. The number of kind changes is tested against SHUFFLES shuffles (fixed seed): many more
  changes than chance = "alternate", many fewer = "runs", else "none" (p < ALPHA).

Pure numpy and deterministic: the same train always gives the same answer.
"""
from __future__ import annotations

import math

import numpy as np

MIN_DROPS = 20
RATIO = 2.0
D_MIN = 2.0
SHUFFLES = 4000
ALPHA = 0.01
NAMES = ["thin", "wide"]


def _two_means(lw: np.ndarray):
    c = np.percentile(lw, [25, 75]).astype(float)
    if c[0] == c[1]:
        c = np.array([lw.min(), lw.max()], dtype=float)
    lab = np.zeros(len(lw), dtype=int)
    for _ in range(100):
        lab = np.abs(lw[:, None] - c[None, :]).argmin(axis=1)
        new = np.array([lw[lab == k].mean() if (lab == k).any() else c[k] for k in (0, 1)])
        if np.allclose(new, c):
            break
        c = new
    return lab, c


def _changes(seq: np.ndarray) -> int:
    return int(np.sum(seq[1:] != seq[:-1]))


def rhythm(widths_s, tops_s, depths) -> dict:
    """widths_s, tops_s (seconds from the slice start, in order) and depths (mV) of a train's drops."""
    w = np.asarray(widths_s, dtype=float)
    tops = np.asarray(tops_s, dtype=float)
    d = np.abs(np.asarray(depths, dtype=float))
    out = {"n": int(len(w)), "intervals_s": [round(float(v), 2) for v in np.diff(tops)], "two_kinds": False,
           "kinds": None, "kind_names": None, "kind_width_s": None, "kind_depth_mv": None, "kind_n": None,
           "transitions": None, "changes": None, "changes_expected": None, "pattern": None, "p": None}
    ok = np.isfinite(w) & (w > 0)
    if len(w) < MIN_DROPS or ok.sum() < MIN_DROPS:
        return out
    lw = np.log(w[ok])
    lab, c = _two_means(lw)
    if (lab == 0).sum() < 3 or (lab == 1).sum() < 3:
        return out
    v0, v1 = lw[lab == 0].var(), lw[lab == 1].var()
    ashman = math.sqrt(2.0) * abs(c[1] - c[0]) / math.sqrt(v0 + v1 + 1e-12)
    if abs(c[1] - c[0]) < math.log(RATIO) or ashman < D_MIN:
        return out
    thin = int(np.argmin(c))
    kinds = np.full(len(w), -1, dtype=int)           # -1: a drop with no width (no kind)
    kinds[ok] = np.where(lab == thin, 0, 1)
    known = kinds[kinds >= 0]
    n, n_k = len(known), [int((known == 0).sum()), int((known == 1).sum())]
    trans = {}
    for a in (0, 1):
        for b in (0, 1):
            obs = int(np.sum((kinds[:-1] == a) & (kinds[1:] == b)))
            exp = n_k[a] * (n_k[b] - (1 if a == b else 0)) / n
            trans[f"{NAMES[a]}->{NAMES[b]}"] = {"obs": obs, "exp": round(exp, 2), "ratio": round(obs / exp, 2) if exp > 0 else None}
    obs_changes = _changes(known)
    rng = np.random.default_rng(20261208)
    perm = np.array([_changes(rng.permutation(known)) for _ in range(SHUFFLES)])
    p_alt = (int(np.sum(perm >= obs_changes)) + 1) / (SHUFFLES + 1)
    p_runs = (int(np.sum(perm <= obs_changes)) + 1) / (SHUFFLES + 1)
    pattern = "alternate" if p_alt < ALPHA else "runs" if p_runs < ALPHA else "none"
    dd = d if len(d) == len(w) else np.full(len(w), np.nan)
    out.update({
        "two_kinds": True, "kinds": [int(k) for k in kinds], "kind_names": NAMES,
        "kind_width_s": [round(float(np.median(w[kinds == k])), 2) for k in (0, 1)],
        "kind_depth_mv": [round(float(np.nanmedian(dd[kinds == k])), 3) if np.isfinite(dd[kinds == k]).any() else None
                          for k in (0, 1)],
        "kind_n": n_k, "transitions": trans, "changes": obs_changes,
        "changes_expected": round(float(perm.mean()), 1), "pattern": pattern,
        "p": round(float(min(p_alt, p_runs)), 4),
    })
    return out
