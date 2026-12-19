"""End-to-end error-analysis lab (brief §10): failure -> label -> promote -> rerun.

A deliberately failing run (skill degraded) is analyzed, one failure labeled
with the taxonomy, promoted into a regression-case candidate patch, and the
loop closes with a rerun of the same benchmark at restored skill proving the
fix clears the signal. Uses only the public CLI surface + the analysis API.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from agent_eval_harness.analysis.labels import save_labels
from agent_eval_harness.analysis.taxonomy import FailureLabel
from agent_eval_harness.analysis.traces import case_summaries_from_run, select_representative
from agent_eval_harness.cli.app import main
from agent_eval_harness.core.paths import default_runs_dir
from agent_eval_harness.core.schemas import to_jsonable
from agent_eval_harness.registry.registry import load_benchmark
from agent_eval_harness.runner.runner import BenchmarkRunner, RunConfig

pytestmark = pytest.mark.agent_eval


def _cli(*argv: str) -> int:
    return main(list(argv))


def test_error_analysis_lab(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    runs = tmp_path / "runs"
    runs.mkdir()
    monkeypatch.setenv("AEH_RUNS_DIR", str(runs))

    # 1. A failing agent trace: skill knocked down to 0.3 on react_basic.
    bm = load_benchmark("react_basic")
    runner = BenchmarkRunner(bm, RunConfig(benchmark="react_basic", skill=0.3))
    rec = runner.run()
    failures = [v for v in rec.verdicts if not v.passed]
    assert failures, "degraded skill must produce failures to analyze"

    # 2. Analyze the run: representative failures surface with metadata.
    rc = _cli("analyze", rec.run_id, "--json")
    assert rc == 0
    summaries = case_summaries_from_run(to_jsonable(rec))
    picked = select_representative(summaries, per_shape=3)
    assert picked, "representative selection must pick failures"

    # 3. Categorize the failure with the versioned taxonomy.
    target = picked[0]
    labels = [
        FailureLabel(
            case_id=target.case_id,
            run_id=rec.run_id,
            dimensions=["invalid_final_answer"],
            evidence=f"final_answer={target.final_answer!r} failed {target.failed_evaluators}",
            labeler="human:principal-eng",
            labeled_at="2026-12-19T00:00:00Z",
        )
    ]
    store = tmp_path / "labels.json"
    save_labels(labels, store)

    # 4. Promote into a regression-case candidate (a patch, not a dataset write).
    rc = _cli("promote", rec.run_id, target.case_id, "--labels", str(store))
    assert rc == 0

    # 5. Targeted fix: restore skill and rerun — the same cases now pass.
    fixed = BenchmarkRunner(bm, RunConfig(benchmark="react_basic", skill=0.85))
    rec2 = fixed.run()
    still_failing = [v for v in rec2.verdicts if not v.passed and v.case_id == target.case_id]
    assert not still_failing, "the fixed rerun must clear the promoted case"
    assert rec2.pass_rate > rec.pass_rate, "restored skill must raise the pass rate"

    # 6. Rerun evidence is recorded under the same runs dir, nothing overwritten.
    ids = [p.stem for p in runs.glob("*.json")]
    assert rec.run_id in ids and rec2.run_id in ids
    assert len(set(ids)) == len(ids)
