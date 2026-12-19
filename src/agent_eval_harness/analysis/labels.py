"""Label store + promote-to-regression workflow (why: brief §10 step 7).

A label file is a small JSON document mapping (run_id, case_id) to FailureLabel
records. Promotion turns a labeled failure into a candidate regression case:
the JSON patch an engineer can review before it joins a dataset — never an
automatic dataset mutation (AGENTS.md: dataset changes go through validate).

The store is deliberately file-based and single-purpose: no database, no
queue; if this ever becomes a bottleneck, MEASURE first (brief §27).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from agent_eval_harness.analysis.taxonomy import (
    TAXONOMY,
    TAXONOMY_VERSION,
    FailureLabel,
    TaxonomyStats,
)
from agent_eval_harness.analysis.traces import CaseSummary
from agent_eval_harness.core.errors import InfraError


def save_labels(labels: list[FailureLabel], path: str | Path) -> dict[str, Any]:
    """Write labels as JSON, refusing mixed taxonomy versions."""
    versions = {lb.taxonomy_version for lb in labels}
    if len(versions) > 1:
        raise InfraError(f"mixed taxonomy versions in one store: {sorted(versions)}")
    payload = {
        "taxonomy_version": TAXONOMY_VERSION,
        "labels": [
            {
                "case_id": lb.case_id,
                "run_id": lb.run_id,
                "dimensions": lb.dimensions,
                "evidence": lb.evidence,
                "labeler": lb.labeler,
                "labeled_at": lb.labeled_at,
                "taxonomy_version": lb.taxonomy_version,
            }
            for lb in labels
        ],
    }
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return {"labels": len(labels), "path": str(p), "taxonomy_version": TAXONOMY_VERSION}


def load_labels(path: str | Path) -> list[FailureLabel]:
    """Load + validate labels; unknown dimensions are a hard error."""
    p = Path(path)
    if not p.is_file():
        raise InfraError(f"label store not found: {p}")
    data = json.loads(p.read_text(encoding="utf-8"))
    store_version = data.get("taxonomy_version", "")
    if store_version != TAXONOMY_VERSION:
        raise InfraError(
            f"label store taxonomy {store_version!r} != harness {TAXONOMY_VERSION!r}; "
            "re-label or migrate the store before analysis"
        )
    labels: list[FailureLabel] = []
    for raw in data.get("labels", []):
        lb = FailureLabel(
            case_id=raw.get("case_id", ""),
            run_id=raw.get("run_id", ""),
            dimensions=list(raw.get("dimensions", [])),
            evidence=raw.get("evidence", ""),
            labeler=raw.get("labeler", ""),
            labeled_at=raw.get("labeled_at", ""),
            taxonomy_version=raw.get("taxonomy_version", store_version),
        )
        problems = lb.validate()
        if problems:
            raise InfraError(f"invalid label for case {lb.case_id}: {problems}")
        labels.append(lb)
    return labels


def stats(labels: list[FailureLabel], total_runs: int = 1) -> TaxonomyStats:
    """Aggregate dimension counts."""
    st = TaxonomyStats(total_runs=total_runs)
    for lb in labels:
        st.add(lb)
    return st


def promote_to_regression_case(
    summary: CaseSummary, labels: list[FailureLabel]
) -> dict[str, Any]:
    """Candidate regression case from a labeled failure (review artifact).

    Output is a PATCH, not a dataset write: {case skeleton, labels, provenance}.
    The engineer reviews it, then (if accepted) routes it through the normal
    dataset change flow (scripts/generate_datasets.py + validate + gate),
    which keeps the byte-identical regeneration contract intact.
    """
    mine = [lb for lb in labels if lb.case_id == summary.case_id and lb.run_id == summary.run_id]
    if not mine:
        raise InfraError(
            f"no labels for {summary.case_id} in run {summary.run_id}; "
            "a regression case must carry its failure evidence"
        )
    dims = sorted({d for lb in mine for d in lb.dimensions})
    return {
        "kind": "regression_case_candidate",
        "case_id": summary.case_id,
        "run_id": summary.run_id,
        "source_benchmark": summary.pattern or "unknown",
        "failure_dimensions": dims,
        "evidence": [lb.evidence for lb in mine],
        "observed": {
            "failure_class": summary.failure_class,
            "failed_evaluators": summary.failed_evaluators,
            "final_answer": summary.final_answer[:200],
            "tool_calls": summary.tool_calls,
            "loop_detected": summary.loop_detected,
        },
        "provenance": {
            "taxonomy_version": TAXONOMY_VERSION,
            "labelers": sorted({lb.labeler for lb in mine}),
            "promotion_policy": "review-then-manual-dataset-change",
        },
        "acceptance": {
            "rerun_command": (
                f"agent-eval regression {summary.run_id} --baseline main "
                "(after the candidate case is added and the baseline re-promoted)"
            ),
            "must_reproduce": "the underlying defect must fail the same way before the fix",
            "must_pass_after_fix": "the targeted fix must clear the case without dropping others",
        },
    }
