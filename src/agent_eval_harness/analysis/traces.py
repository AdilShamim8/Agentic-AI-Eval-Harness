"""Trace ingestion for systematic error analysis (why: brief §10).

Imports SANITIZED run artifacts — the events.jsonl + run.json pair the runner
already persists — and turns them into analysis-ready case summaries:
observable evidence per case (verdict, failed evaluators, failure class,
final answer, tool-call count, loop flag). Sanitization happens at the export
boundary via security/redaction.py; this module never re-fetches or re-runs
anything, so importing traces cannot touch the network or mutate runs.

Design decisions:
- Read-only: no file under evals/ is opened for write anywhere here.
- Tolerant to missing/extra fields (analysis must not crash on old records)
  but STRICT about required identity fields (run_id, case_id) — a trace we
  cannot identify is rejected loudly rather than guessed.
- `select_representative` implements stratified selection: the cases a
  reviewer should look at first (all distinct failure shapes, not 40 copies
  of the same one).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from agent_eval_harness.core.errors import InfraError


@dataclass
class CaseSummary:
    """Observable summary of one case in one run (no internal reasoning)."""

    run_id: str
    case_id: str
    pattern: str = ""
    category: str = ""
    passed: bool = True
    failure_class: str = "none"
    failed_evaluators: list[str] = field(default_factory=list)
    final_answer: str = ""
    tool_calls: int = 0
    loop_detected: bool = False
    scores: dict[str, float] = field(default_factory=dict)


def load_run_record(path: str | Path) -> dict[str, Any]:
    """Load a run.json; identity fields are mandatory."""
    p = Path(path)
    if not p.is_file():
        raise InfraError(f"run record not found: {p}")
    try:
        rec = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InfraError(f"run record unreadable: {p}: {exc}") from exc
    if not rec.get("run_id"):
        raise InfraError(f"run record missing run_id: {p}")
    return rec


def load_events(path: str | Path) -> list[dict[str, Any]]:
    """Load an events.jsonl (empty file -> empty list, that is valid)."""
    p = Path(path)
    if not p.is_file():
        return []
    out: list[dict[str, Any]] = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            # tolerate truncated tail lines from a killed run, keep the rest
            continue
    return out


def case_summaries_from_run(rec: dict[str, Any]) -> list[CaseSummary]:
    """Project a run record's verdicts into CaseSummary objects."""
    run_id = rec.get("run_id", "")
    out: list[CaseSummary] = []
    for v in rec.get("verdicts", []):
        cid = v.get("case_id", "")
        if not cid:
            # identity is required; skip-with-noise would hide corruption
            raise InfraError(f"verdict without case_id in run {run_id}")
        out.append(
            CaseSummary(
                run_id=run_id,
                case_id=cid,
                pattern=v.get("pattern", ""),
                category=v.get("category", ""),
                passed=bool(v.get("passed", True)),
                failure_class=v.get("failure_class", "none"),
                failed_evaluators=list(v.get("failed_evaluators", [])),
                final_answer=v.get("final_answer", ""),
                tool_calls=int(v.get("tool_calls", 0)),
                loop_detected=bool(v.get("loop_detected", False)),
                scores=dict(v.get("scores", {})),
            )
        )
    return out


def select_representative(summaries: list[CaseSummary], per_shape: int = 3) -> list[CaseSummary]:
    """Stratified selection of failures for inspection.

    Shape = (failure_class, tuple(failed_evaluators)). One or two identical
    failures teach a reviewer nothing new; three examples per distinct shape
    confirm the pattern is systematic, and pass everything else. Cases with
    evaluator/infra failure classes surface first: mis-evaluation poisons
    every downstream label (AGENTS.md rule 4).
    """
    by_shape: dict[tuple[str, tuple[str, ...]], list[CaseSummary]] = {}
    for s in summaries:
        if s.passed:
            continue
        key = (s.failure_class, tuple(sorted(s.failed_evaluators)))
        by_shape.setdefault(key, []).append(s)
    order = sorted(
        by_shape.items(),
        key=lambda kv: (
            kv[0][0] != "evaluator_error" and kv[0][0] != "infrastructure_failure",
            kv[0][0],
            kv[0][1],
        ),
    )
    out: list[CaseSummary] = []
    for _key, group in order:
        out.extend(group[:per_shape])
    return out
