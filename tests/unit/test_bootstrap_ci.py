"""Bootstrap Δ CI for pass-rate differences (roadmap M6) — tests.

Statistical contract:
- deterministic: same inputs + seed -> byte-identical interval
- honest about degenerate samples (n=0 -> zeros, never an invented interval)
- the interval brackets the observed delta and shrinks as samples grow
- it is REPORTED uncertainty: gate verdicts stay under the min-cases policy
"""

from __future__ import annotations

from agent_eval_harness.comparison.compare import compare_runs
from agent_eval_harness.core.schemas import AgentRunOutcome, CaseVerdict, RunRecord, Trajectory
from agent_eval_harness.metrics.aggregation import bootstrap_delta_ci


def test_bootstrap_deterministic_same_seed():
    a = bootstrap_delta_ci(40, 56, 46, 56)
    b = bootstrap_delta_ci(40, 56, 46, 56)
    assert a == b
    assert a["method"] == "percentile-bootstrap"
    assert a["repeats"] == b["repeats"]


def test_bootstrap_degenerate_samples_return_zeros_not_invented_intervals():
    r = bootstrap_delta_ci(0, 0, 5, 8)
    assert r["ci_low"] == 0.0 and r["ci_high"] == 0.0
    assert "insufficient sample" in r["note"]


def test_bootstrap_contains_observed_delta_and_shrinks_with_n():
    small = bootstrap_delta_ci(4, 8, 6, 8)
    large = bootstrap_delta_ci(40, 80, 60, 80)
    # observed delta 0.25 / 0.25 both bracketed
    assert small["ci_low"] <= 0.25 <= small["ci_high"]
    assert large["ci_low"] <= 0.25 <= large["ci_high"]
    # more data -> tighter interval
    assert (large["ci_high"] - large["ci_low"]) < (small["ci_high"] - small["ci_low"])


def test_bootstrap_identical_samples_center_on_zero():
    r = bootstrap_delta_ci(10, 20, 10, 20)
    assert r["delta"] == 0.0
    assert r["ci_low"] <= 0.0 <= r["ci_high"]
    # measured: two 20-case 50% samples give a null interval of +/-0.30;
    # assert it stays roughly symmetric-null, not one-sided-wide
    assert r["ci_high"] - r["ci_low"] <= 0.65
    assert abs(r["ci_high"] + r["ci_low"]) <= 0.05  # centered on zero


def _verdict(cid: str, passed: bool) -> CaseVerdict:
    return CaseVerdict(
        case_id=cid,
        pattern="react",
        category="normal",
        passed=passed,
        scores={"task_checks": 1.0 if passed else 0.0},
    )


def _run(run_id: str, passed_flags: list[bool]) -> RunRecord:
    return RunRecord(
        run_id=run_id,
        benchmark="react_basic",
        benchmark_version="1.0",
        agent="builtin:react",
        agent_pattern="react",
        seed=20260912,
        ablation="full",
        versions={},
        config={},
        verdicts=[_verdict(f"c{i}", p) for i, p in enumerate(passed_flags)],
        metrics={"pass_rate": sum(passed_flags) / len(passed_flags), "cases": len(passed_flags)},
    )


def test_compare_runs_reports_bootstrap_delta():
    a = _run("a", [True] * 6 + [False] * 2)
    b = _run("b", [True] * 7 + [False] * 1)
    comp = compare_runs(a, b)
    bd = comp.bootstrap_delta
    assert bd["delta"] == round(7 / 8 - 6 / 8, 4)
    assert bd["ci_low"] <= bd["delta"] <= bd["ci_high"]
    assert bd["repeats"] == 10_000
