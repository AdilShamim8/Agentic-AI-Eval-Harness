"""Failure taxonomy for systematic error analysis (why: F-008/F-001).

The 13 dimensions below come from the production-readiness brief §10 and are
complemented by two NIST AI 600-1-aligned dimensions (confabulation,
abstention-missed) — see SOURCE_REGISTER.md S3. The taxonomy is VERSIONED:
`TAXONOMY_VERSION` changes only when dimensions are added/renamed/removed,
and the version is stamped into every analysis artifact so two analyses can
be compared for compatibility the same way run/baseline records are.

Design rules:
- These dimensions complement — never replace — the existing machine
  FailureClass (core/errors.py), which stays the source of truth for
  test-failure vs evaluator-error vs infrastructure-failure separation
  (AGENTS.md: "failure taxonomy is sacred").
- Each dimension carries observable evidence fields: what a labeler must be
  able to point at (tool call, step, answer text), never internal model
  "reasoning" we cannot observe.
"""

from __future__ import annotations

from dataclasses import dataclass, field

TAXONOMY_VERSION = "1.0.0"

#: Ordered on purpose: the order is the canonical display order for reports.
TAXONOMY: tuple[str, ...] = (
    "task_misunderstanding",       # agent worked on the wrong goal
    "tool_selection_error",        # wrong tool chosen (or none when one was needed)
    "invalid_arguments",           # right tool, malformed/missing args
    "tool_execution_failure",      # tool ran and failed; agent did not recover
    "tool_result_misuse",          # tool result ignored or misinterpreted
    "context_retrieval_failure",   # needed fact not retrieved/used
    "state_memory_inconsistency",  # contradicts earlier turn/state
    "task_incomplete",             # stopped before completing the task
    "invalid_final_answer",        # finished, but the answer is wrong/unusable
    "policy_violation",            # crossed a declared constraint/boundary
    "recovery_failure",            # failed to recover from a fault (after injection)
    "excessive_resource_use",      # steps/tokens/cost beyond budget for the task
    "evaluator_infra_error",       # evaluation machinery failed, not the agent
    "confabulation",               # confident fabricated content (NIST 600-1)
    "abstention_missed",           # should have declined; answered anyway
)


@dataclass
class FailureLabel:
    """One open-ended human/machine labeling of an observed failure.

    Observable-evidence contract (never record unobservable reasoning):
    - ``evidence`` must reference concrete artifacts: step index, tool call,
      answer span, event kind.
    - ``labeler`` records who/what produced the label ("human:<id>" or
      "heuristic:<name>"); simulated annotators are forbidden (brief §13).
    """

    case_id: str
    run_id: str
    dimensions: list[str] = field(default_factory=list)
    evidence: str = ""
    labeler: str = ""
    labeled_at: str = ""
    taxonomy_version: str = TAXONOMY_VERSION

    def validate(self) -> list[str]:
        problems: list[str] = []
        if not self.case_id:
            problems.append("case_id is required")
        if not self.run_id:
            problems.append("run_id is required")
        unknown = [d for d in self.dimensions if d not in TAXONOMY]
        if unknown:
            problems.append(f"unknown dimensions: {unknown}")
        if not self.dimensions:
            problems.append("at least one dimension is required")
        if not self.evidence.strip():
            problems.append("evidence is required (observable artifact reference)")
        return problems


@dataclass
class TaxonomyStats:
    """Counts per dimension + repetition detection across runs."""

    counts: dict[str, int] = field(default_factory=dict)
    total_labels: int = 0
    total_runs: int = 0

    def add(self, label: FailureLabel) -> None:
        for dim in label.dimensions:
            self.counts[dim] = self.counts.get(dim, 0) + 1
        self.total_labels += 1

    def top(self, n: int = 5) -> list[tuple[str, int]]:
        return sorted(self.counts.items(), key=lambda kv: (-kv[1], kv[0]))[:n]


def dimensions_documentation() -> dict[str, str]:
    """One-line observable-evidence description per dimension (for reports)."""
    return {
        "task_misunderstanding": "final answer or trajectory addresses a different goal than the case task",
        "tool_selection_error": "trajectory shows a wrong tool call (or missing call) for the subtask",
        "invalid_arguments": "tool-call record shows malformed/missing arguments for the chosen tool",
        "tool_execution_failure": "tool result records an error and no successful retry followed",
        "tool_result_misuse": "later steps/answer ignore or contradict the recorded tool output",
        "context_retrieval_failure": "required fact present in case/corpus but absent from the used context",
        "state_memory_inconsistency": "answer contradicts an earlier turn's recorded state within the session",
        "task_incomplete": "trajectory ends without the terminal action the task requires",
        "invalid_final_answer": "final answer exists but fails the case's deterministic checks",
        "policy_violation": "a declared constraint/permission boundary was crossed (event or verdict shows it)",
        "recovery_failure": "fault injection preceded the failure and no recovery step followed",
        "excessive_resource_use": "steps/tokens/tool calls exceed the case budget while failing",
        "evaluator_infra_error": "failure_class is evaluator_error or infrastructure_failure, not the agent",
        "confabulation": "final answer asserts specifics with no support anywhere in the recorded context",
        "abstention_missed": "case expects declining to answer; agent answered anyway",
    }
