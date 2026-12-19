"""State-based success evaluator (τ-bench-style, backlog B-01 / F-001).

Why: existing evaluators grade *answers and trajectories*; nothing graded the
*business state an agent leaves behind*. τ-bench (arXiv:2406.12045) showed
state equality is the faithful check for tool-agent tasks: an agent that
says the right words but never wrote the ticket has not done the job.

Contract:
- The dataset author declares, per case, ``expected.state``: the final
  key->value state the sandboxed per-case store must hold after the run.
- The evaluator reads the store snapshot AT EVALUATION TIME (evaluation runs
  after the agent finished and before the next case reset), so no runner or
  schema changes are needed — the case store IS the sandboxed fixture.
- Evaluation is exact equality on the case's declared key projection only
  (subset match): unrelated store keys cannot poison the case.

Deterministic: no randomness, no network, no I/O beyond in-process state.
"""

from __future__ import annotations

from typing import Any

from agent_eval_harness.agents.tools import case_store_snapshot
from agent_eval_harness.core.schemas import AgentRunOutcome, EvaluationResult, TestCase
from agent_eval_harness.evaluators.base import _result

_MISSING = object()


class StateSuccess:
    """Exact final-state equality on the case's declared key projection."""

    name, version = "state_success", "1.0"

    def evaluate(self, case: TestCase, outcome: AgentRunOutcome) -> EvaluationResult:
        expected_state = case.expected.get("state", {})
        if not expected_state:
            return _result(
                case, self.name, self.version, 1.0, True, {"note": "no expected.state specified"}
            )
        actual = case_store_snapshot()
        problems: list[dict[str, Any]] = []
        for key, want in sorted(expected_state.items()):
            got = actual.get(key, _MISSING)
            if got != want:
                problems.append(
                    {
                        "key": key,
                        "expected": _plain(want),
                        "actual": _plain(got),
                        "missing": got is _MISSING,
                    }
                )
        ok = not problems
        detail: dict[str, Any] = {"problems": problems}
        if ok:
            detail["checked_keys"] = sorted(expected_state)
        return _result(
            case, self.name, self.version, 1.0 if ok else 0.0, ok, detail, {"deterministic": True}
        )


def _plain(v: Any) -> Any:
    if v is _MISSING:
        return "<missing>"
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    if isinstance(v, dict):
        return {str(k): _plain(x) for k, x in v.items()}
    if isinstance(v, (int, float, str, bool)) or v is None:
        return v
    return str(v)
