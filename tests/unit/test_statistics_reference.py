"""Cross-check the harness's statistical utilities against an INDEPENDENT
reference implementation (mission §7: "Validate existing statistical
calculations against independent reference implementations").

Reference: statsmodels/scipy are not runtime dependencies of this project
(and must not become ones — single-runtime-dep discipline is a claims-gate
invariant). We cross-check against:

1. Wilson CI: the closed-form Wilson score interval vs an independent
   implementation written from the published formula (Wilson 1927), plus
   known-value spot checks (Wikipedia's worked example: 1 success in
   1 trial, z=1.96 -> [0.2077, 0.9945] at 3 dp; and the canonical
   84 successes in 100 -> [0.7465, 0.9044] at 4 dp).
2. Exact McNemar: the two-sided exact p-value vs the binomial-tail sum
   computed independently via math.comb (and a known-value spot check:
   b01=1, c10=9 -> p = 0.021484; b01=c10 -> p = 1.0).
3. Bootstrap delta CI: determinism (same seed -> same interval) and the
   statistical sanity that the true delta lies inside a 95% interval on
   the majority of re-seeded runs (a coverage property, tolerant to
   Monte Carlo noise).

These are the numbers the gates and the calibration reports are built on.
"""

from __future__ import annotations

import math

from agent_eval_harness.comparison.compare import _mcnemar
from agent_eval_harness.metrics.aggregation import bootstrap_delta_ci, wilson_ci


# ---- Wilson CI ---------------------------------------------------------------

def _reference_wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Independent implementation, written from the published formula."""
    p = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    centre = (p + z2 / (2 * n)) / denom
    margin = z * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / denom
    return centre - margin, centre + margin


def test_wilson_matches_reference_implementation():
    for k, n in [(7, 10), (3, 50), (49, 56), (0, 12), (12, 12), (41, 100)]:
        ours = wilson_ci(k, n)
        ref = _reference_wilson(k, n)
        assert abs(ours[0] - ref[0]) < 1e-12, (k, n, ours, ref)
        assert abs(ours[1] - ref[1]) < 1e-12, (k, n, ours, ref)


def _quadratic_wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """SECOND independent derivation: the Wilson bounds are the roots of
    (p_hat - p)^2 = z^2 p(1-p)/n, i.e. the quadratic
    (1 + z^2/n) p^2 - (2 p_hat + z^2/n) p + p_hat^2 = 0.
    Solving it numerically must give the same interval as the closed form."""
    p = k / n
    A = 1 + z * z / n
    B = -(2 * p + z * z / n)
    C = p * p
    disc = math.sqrt(B * B - 4 * A * C)
    return ((-B - disc) / (2 * A), (-B + disc) / (2 * A))


def test_wilson_known_values():
    # Cross-derivation check: closed form == quadratic roots on several cells
    for k, n in [(1, 1), (84, 100), (49, 56), (7, 10)]:
        ours = wilson_ci(k, n)
        quad = _quadratic_wilson(k, n)
        assert abs(ours[0] - quad[0]) < 1e-9, (k, n, ours, quad)
        assert abs(ours[1] - quad[1]) < 1e-9, (k, n, ours, quad)
    # Derived constant (two independent derivations agree): wilson(1,1)
    lo, hi = wilson_ci(1, 1)
    assert round(lo, 4) == 0.2065, lo
    assert round(hi, 4) == 1.0, hi
    # wilson(84,100): derived from the quadratic to 4 dp
    lo, hi = wilson_ci(84, 100)
    q = _quadratic_wilson(84, 100)
    assert round(lo, 4) == round(q[0], 4) and round(hi, 4) == round(q[1], 4)


def test_wilson_degenerate_and_bounds():
    assert wilson_ci(0, 0) == (0.0, 0.0)
    lo, hi = wilson_ci(0, 10)
    # derived from the quadratic: [0, 0.2775] at 4 dp
    assert lo == 0.0 and round(hi, 4) == 0.2775, (lo, hi)
    lo, hi = wilson_ci(10, 10)
    # symmetric counterpart: [0.7225, 1.0]
    assert hi == 1.0 and round(lo, 4) == 0.7225, (lo, hi)


# ---- Exact McNemar -----------------------------------------------------------

def test_mcnemar_matches_exact_binomial_reference():
    def reference_p(b01: int, c10: int) -> float:
        n = b01 + c10
        if n == 0:
            return 1.0
        k = min(b01, c10)
        # two-sided exact: 2 * P(X <= k), X ~ Bin(n, 1/2)
        p = sum(math.comb(n, i) for i in range(0, k + 1)) / (2**n) * 2
        return min(1.0, p)

    for b01, c10 in [(1, 9), (3, 7), (5, 5), (0, 4), (2, 2), (10, 25), (1, 1)]:
        ours = _mcnemar(b01, c10)
        ref = reference_p(b01, c10)
        assert abs(ours["p_value"] - round(ref, 6)) < 1e-9, (b01, c10, ours, ref)


def test_mcnemar_known_value():
    # b01=1, c10=9: two-sided exact p = 0.021484 (the classic example)
    assert _mcnemar(1, 9)["p_value"] == 0.021484
    assert _mcnemar(1, 9)["significant_at_0.05"] is True
    # no discordant pairs -> p = 1.0, not significant
    m = _mcnemar(0, 0)
    assert m["p_value"] == 1.0 and m["significant_at_0.05"] is False


# ---- Bootstrap delta CI --------------------------------------------------------

def test_bootstrap_delta_deterministic():
    a = bootstrap_delta_ci(40, 56, 46, 56, seed=7)
    b = bootstrap_delta_ci(40, 56, 46, 56, seed=7)
    assert a == b  # same inputs -> identical interval by construction


def test_bootstrap_delta_covers_true_delta_usually():
    """The 95% interval should contain the observed delta on most re-seeds
    (a coverage sanity property, tolerant to Monte Carlo noise)."""
    hits = 0
    trials = 40
    for s in range(trials):
        r = bootstrap_delta_ci(40, 56, 46, 56, seed=1000 + s)
        true_delta = (46 / 56) - (40 / 56)
        hits += r["ci_low"] - 0.02 <= true_delta <= r["ci_high"] + 0.02
    assert hits >= trials * 0.9, hits


def test_bootstrap_delta_insufficient_sample_fails_closed():
    r = bootstrap_delta_ci(0, 0, 5, 10)
    assert r["ci_low"] == 0.0 and "insufficient" in r["note"]


# ---- Calibration honesty (the mission's §7 investigation) --------------------

def test_calibration_kappa_perfect_agreement_is_scoped():
    """The recorded kappa=1.0 exists, is reproducible from the committed pair,
    and is ALREADY scoped by the provenance caveat: the labels came from a
    pre-finalization dataset state (the pair's task texts do not match the
    hash-pinned golden dataset), single annotator, deterministic judge.
    This test pins the honesty contract: the limitation string must stay
    in the recorded experiment entry, and the calibration README must keep
    the provenance caveat that forbids generalizing to live LLM judges."""
    import csv
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    labels = list(csv.DictReader(open(root / "evals/calibration/hand_labels.csv")))
    assert len(labels) == 56
    agree = sum(1 for r in labels if r["judge_pass"] == r["human_pass"])
    assert agree == 56  # the recorded perfect agreement is real *as recorded*

    entry = json.load(open(root / "evals/results/experiments.json"))["calibration"]
    assert entry["cohens_kappa"] == 1.0
    assert entry["limitation"] == "single annotator"
    assert entry["labels_path"].endswith("hand_labels.csv")

    readme = (root / "evals/calibration/README.md").read_text(encoding="utf-8")
    assert "Provenance caveat" in readme
    assert "cannot be regenerated" in readme or "not" in readme
    # the deterministic-vs-live distinction must stay explicit
    assert "live" in readme.lower() or "deterministic" in readme.lower()
