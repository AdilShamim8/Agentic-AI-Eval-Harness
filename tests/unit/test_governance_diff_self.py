"""Governance: a baseline diffed against itself is comparable with zero deltas."""

from pathlib import Path

from agent_eval_harness.regression.engine import load_baseline
from agent_eval_harness.regression.governance import diff_baselines

BASES = str(Path(__file__).resolve().parents[2] / "evals" / "baselines")


def test_self_diff_zero():
    main = load_baseline("main", baselines_dir=BASES)
    d = diff_baselines(main, main)
    assert d["comparable"]
    assert d["overall"]["delta"] == 0
    assert all(e["delta"] == 0 for e in d["per_evaluator"])
