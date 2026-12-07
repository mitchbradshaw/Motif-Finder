"""The NeurIPS demo's train rhythm (scripts/neurips_demo/rhythm.py, 8 Dec): a train's drops split into two kinds by
width when there are two, and what follows what is compared with a shuffled order. Pure numpy; conda's pytest."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "neurips_demo"))

import rhythm as R  # noqa: E402


def _train(kinds, seed=0):
    """Drops every ~8 min, thin (6 s) or wide (25 s) as `kinds` says, with a little jitter."""
    rng = np.random.default_rng(seed)
    widths = [(6.0 if k == 0 else 25.0) * rng.uniform(0.85, 1.15) for k in kinds]
    tops = np.cumsum(rng.uniform(420, 540, len(kinds)))
    return widths, tops


def test_an_alternating_train_reads_as_alternating():
    kinds = [i % 2 for i in range(60)]
    kinds[10], kinds[30] = kinds[11], kinds[31]          # not perfectly regular
    w, tops = _train(kinds)
    r = R.rhythm(w, tops, depths=[10.0] * len(w))
    assert r["two_kinds"] and r["kind_names"] == ["thin", "wide"]
    assert abs(r["kind_width_s"][0] - 6.0) < 1.0 and abs(r["kind_width_s"][1] - 25.0) < 3.0
    assert r["pattern"] == "alternate" and r["p"] < 0.01
    t = r["transitions"]
    assert t["wide->wide"]["ratio"] < 0.5 and t["thin->wide"]["ratio"] > 1.3


def test_a_train_in_runs_reads_as_runs():
    kinds = [0] * 15 + [1] * 15 + [0] * 15 + [1] * 15
    w, tops = _train(kinds, seed=1)
    r = R.rhythm(w, tops, depths=[10.0] * len(w))
    assert r["two_kinds"] and r["pattern"] == "runs" and r["p"] < 0.01


def test_a_shuffled_train_reads_as_no_pattern():
    rng = np.random.default_rng(5)
    kinds = list(rng.integers(0, 2, 80))
    w, tops = _train(kinds, seed=2)
    r = R.rhythm(w, tops, depths=[10.0] * len(w))
    assert r["two_kinds"] and r["pattern"] == "none"


def test_one_kind_of_drop_is_not_split():
    rng = np.random.default_rng(3)
    w = list(rng.uniform(9, 12, 50))
    tops = np.cumsum(rng.uniform(420, 540, 50))
    r = R.rhythm(w, tops, depths=[10.0] * 50)
    assert r["two_kinds"] is False and r["kinds"] is None and r["pattern"] is None
    assert len(r["intervals_s"]) == 49


def test_the_same_train_gives_the_same_answer():
    kinds = [i % 2 for i in range(40)]
    w, tops = _train(kinds)
    assert R.rhythm(w, tops, depths=[1.0] * 40) == R.rhythm(w, tops, depths=[1.0] * 40)
