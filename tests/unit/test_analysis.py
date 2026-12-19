"""analysis: taxonomy, trace ingestion, labels, promotion — table-driven tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from agent_eval_harness.analysis.labels import (
    load_labels,
    promote_to_regression_case,
    save_labels,
    stats,
)
from agent_eval_harness.analysis.taxonomy import (
    TAXONOMY,
    TAXONOMY_VERSION,
    FailureLabel,
    TaxonomyStats,
    dimensions_documentation,
)
from agent_eval_harness.analysis.traces import (
    CaseSummary,
    case_summaries_from_run,
    load_run_record,
    select_representative,
)
from agent_eval_harness.core.errors import InfraError


# ---------------------------------------------------------------- taxonomy


def test_taxonomy_contains_brief_dimensions_and_nist_additions():
    required = {
        "task_misunderstanding",
        "tool_selection_error",
        "invalid_arguments",
        "tool_execution_failure",
        "tool_result_misuse",
        "context_retrieval_failure",
        "state_memory_inconsistency",
        "task_incomplete",
        "invalid_final_answer",
        "policy_violation",
        "recovery_failure",
        "excessive_resource_use",
        "evaluator_infra_error",
        "confabulation",
        "abstention_missed",
    }
    assert required == set(TAXONOMY)
    assert len(TAXONOMY) == len(set(TAXONOMY)), "no duplicate dimensions"
    assert dimensions_documentation().keys() == set(TAXONOMY)


def test_label_validation_rejects_unknown_dimensions_and_empty_evidence():
    lb = FailureLabel(
        case_id="c1", run_id="r1", dimensions=["not_a_dimension"], evidence="", labeler="human:a"
    )
    problems = lb.validate()
    assert any("unknown dimensions" in p for p in problems)
    assert any("evidence is required" in p for p in problems)


def test_label_validation_ok_for_valid_label():
    lb = FailureLabel(
        case_id="c1",
        run_id="r1",
        dimensions=["confabulation"],
        evidence="answer span has no source",
        labeler="human:a",
    )
    assert lb.validate() == []


def test_stats_top_orders_by_count_then_name():
    st = TaxonomyStats()
    for _ in range(3):
        st.add(
            FailureLabel(case_id="a", run_id="r", dimensions=["invalid_arguments"], evidence="x")
        )
    for _ in range(1):
        st.add(FailureLabel(case_id="b", run_id="r", dimensions=["confabulation"], evidence="x"))
    assert st.top() == [("invalid_arguments", 3), ("confabulation", 1)]
    assert st.total_labels == 4


# ----------------------------------------------------------------- traces


def _run_rec() -> dict:
    return {
        "run_id": "run-abc",
        "verdicts": [
            {
                "case_id": "react-norm-001",
                "pattern": "react",
                "category": "normal",
                "passed": False,
                "failure_class": "test_failure",
                "failed_evaluators": ["exact_match", "task_checks"],
                "final_answer": "6510",
                "tool_calls": 3,
                "loop_detected": False,
                "scores": {"exact_match": 0.0},
            },
            {
                "case_id": "react-norm-002",
                "pattern": "react",
                "category": "normal",
                "passed": False,
                "failure_class": "evaluator_error",
                "failed_evaluators": ["llm_answer_correctness"],
                "final_answer": "",
                "tool_calls": 2,
            },
            {
                "case_id": "react-norm-003",
                "pattern": "react",
                "passed": True,
                "failure_class": "none",
            },
        ],
    }


def test_case_summaries_project_verdicts():
    got = case_summaries_from_run(_run_rec())
    assert len(got) == 3
    assert got[0].run_id == "run-abc"
    assert got[0].failed_evaluators == ["exact_match", "task_checks"]
    assert got[1].failure_class == "evaluator_error"


def test_case_summaries_reject_verdict_without_case_id():
    rec = _run_rec()
    rec["verdicts"][2]["case_id"] = ""
    with pytest.raises(InfraError):
        case_summaries_from_run(rec)


def test_select_representative_prioritizes_evaluator_errors_and_caps_per_shape():
    summaries = case_summaries_from_run(_run_rec())
    picked = select_representative(summaries, per_shape=3)
    # evaluator_error shape first, passes excluded
    assert picked[0].failure_class == "evaluator_error"
    assert all(not s.passed for s in picked)
    assert len(picked) == 2  # two distinct failure shapes, one each


def test_select_representative_caps_repeated_shapes():
    rec = _run_rec()
    more = [
        {
            "case_id": f"c{i}",
            "pattern": "react",
            "passed": False,
            "failure_class": "test_failure",
            "failed_evaluators": ["exact_match"],
        }
        for i in range(10)
    ]
    rec["verdicts"] = more
    picked = select_representative(case_summaries_from_run(rec), per_shape=3)
    assert len(picked) == 3


def test_load_run_record_requires_identity(tmp_path: Path):
    bad = tmp_path / "run.json"
    bad.write_text(json.dumps({"verdicts": []}), encoding="utf-8")
    with pytest.raises(InfraError):
        load_run_record(bad)
    good = tmp_path / "run2.json"
    good.write_text(json.dumps({"run_id": "x", "verdicts": []}), encoding="utf-8")
    assert load_run_record(good)["run_id"] == "x"


def test_load_events_tolerates_truncated_tail(tmp_path: Path):
    p = tmp_path / "x.events.jsonl"
    p.write_text('{"kind":"case_end","case_id":"a"}\n{"kind":"trunc', encoding="utf-8")
    from agent_eval_harness.analysis.traces import load_events

    evs = load_events(p)
    assert len(evs) == 1


# ----------------------------------------------------------------- labels


def _labels() -> list[FailureLabel]:
    return [
        FailureLabel(
            case_id="react-norm-001",
            run_id="run-abc",
            dimensions=["invalid_final_answer", "excessive_resource_use"],
            evidence="final_answer=6510 vs gold 650; tool_calls=3 > budget 2",
            labeler="human:principal-eng",
            labeled_at="2026-12-19T00:00:00Z",
        ),
        FailureLabel(
            case_id="react-norm-002",
            run_id="run-abc",
            dimensions=["evaluator_infra_error"],
            evidence="evaluator raised before scoring",
            labeler="heuristic:evaluator-error-observer",
            labeled_at="2026-12-19T00:00:00Z",
        ),
    ]


def test_save_and_load_labels_roundtrip(tmp_path: Path):
    path = tmp_path / "labels.json"
    meta = save_labels(_labels(), path)
    assert meta["labels"] == 2
    got = load_labels(path)
    assert len(got) == 2
    assert got[0].dimensions == ["invalid_final_answer", "excessive_resource_use"]
    assert got[0].taxonomy_version == TAXONOMY_VERSION


def test_load_labels_rejects_version_mismatch(tmp_path: Path):
    path = tmp_path / "labels.json"
    save_labels(_labels(), path)
    data = json.loads(path.read_text(encoding="utf-8"))
    data["taxonomy_version"] = "0.0.1-other"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(InfraError):
        load_labels(path)


def test_load_labels_rejects_unknown_dimension(tmp_path: Path):
    path = tmp_path / "labels.json"
    data = {
        "taxonomy_version": TAXONOMY_VERSION,
        "labels": [
            {
                "case_id": "a",
                "run_id": "r",
                "dimensions": ["made_up"],
                "evidence": "x",
                "labeler": "human:a",
            }
        ],
    }
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(InfraError):
        load_labels(path)


def test_stats_aggregates_dimensions():
    st = stats(_labels())
    assert st.counts == {
        "invalid_final_answer": 1,
        "excessive_resource_use": 1,
        "evaluator_infra_error": 1,
    }
    assert st.total_labels == 2


# ------------------------------------------------------------- promotion


def test_promote_to_regression_case_builds_reviewable_patch():
    summaries = case_summaries_from_run(_run_rec())
    labels = _labels()
    patch = promote_to_regression_case(summaries[0], labels)
    assert patch["kind"] == "regression_case_candidate"
    assert patch["failure_dimensions"] == ["excessive_resource_use", "invalid_final_answer"]
    assert patch["observed"]["failure_class"] == "test_failure"
    assert patch["observed"]["final_answer"] == "6510"
    assert patch["provenance"]["taxonomy_version"] == TAXONOMY_VERSION
    assert "rerun_command" in patch["acceptance"]
    # promotion is a patch, never a dataset write:
    assert "dataset_write" not in json.dumps(patch)


def test_promote_requires_labels_for_the_case():
    summaries = case_summaries_from_run(_run_rec())
    other = [
        FailureLabel(
            case_id="other-case", run_id="run-abc", dimensions=["task_incomplete"], evidence="x"
        )
    ]
    with pytest.raises(InfraError):
        promote_to_regression_case(summaries[0], other)
