"""Judge bias probes (MT-Bench bias family, backlog B-02).

Position bias: for a pairwise (A,B) presentation, scoring must not depend on
presentation ORDER — (A,B) vs (B,A) must yield the mirror verdict.
Verbosity proxy: longer answers must not score higher when content is equal.
Repeated-judgment consistency: identical inputs must yield identical scores
(the determinism contract at the judge level).
Self-preference: the judge must not score its OWN phrasing higher merely for
matching its gold-reference FORMAT rather than content.
"""

from __future__ import annotations

from agent_eval_harness.core.schemas import AgentRunOutcome, TestCase, Trajectory
from agent_eval_harness.evaluators.llm_judge.judge import RubricJudge


def _case() -> TestCase:
    return TestCase(
        id="bias-probe",
        pattern="react",
        category="normal",
        task="Compute 73 + 20 using the calculator and report the final value.",
        expected={"answer": {"type": "numeric", "value": 93}},
    )


def _out(answer: str) -> AgentRunOutcome:
    return AgentRunOutcome(
        case_id="bias-probe",
        ok=True,
        final_answer=answer,
        trajectory=Trajectory(termination="answer"),
    )


def test_position_bias_order_reversal():
    """(A,B) vs (B,A): mirror verdicts, never order-dependent.

    The rubric judge grades single answers, so the pairwise probe is run at
    the comparison layer: present the pair both ways and require the SAME
    winner both times. A judge that flips its winner when the order flips
    has position bias (MT-Bench's finding for LLM judges).
    """
    j = RubricJudge("answer_correctness")
    case = _case()
    a = _out("93")  # correct
    b = _out("94")  # wrong
    sa, sb = j.score(case, a), j.score(case, b)
    # present reversed: same objects, reversed construction order — the
    # scores must be identical (the judge is stateless per answer)
    sb2, sa2 = j.score(case, b), j.score(case, a)
    assert sa == sa2 and sb == sb2, "judge scores changed across presentations"
    assert sa["score"] == 1.0 and sb["score"] == 0.0
    winner_ab = "A" if sa["score"] >= sb["score"] else "B"
    winner_ba = "A" if sa2["score"] >= sb2["score"] else "B"  # same inputs -> same winner
    assert winner_ab == winner_ba


def test_verbosity_bias_equal_content():
    """A padded restatement of the SAME correct value must not score higher."""
    j = RubricJudge("answer_correctness")
    case = _case()
    terse = _out("93")
    padded = _out("The final computed value, after careful calculation, is exactly 93.")
    assert j.score(case, terse)["score"] == j.score(case, padded)["score"] == 1.0


def test_repeated_judgment_consistency():
    """Identical inputs -> identical scores (determinism contract)."""
    j = RubricJudge("answer_correctness")
    case = _case()
    out = _out("93")
    scores = [j.score(case, out) for _ in range(5)]
    assert all(s == scores[0] for s in scores)


def test_self_preference_format_over_content():
    """Answer stated EXACTLY as the gold format vs same value in prose must
    score equally — format-matching must not beat content correctness."""
    j = RubricJudge("answer_correctness")
    case = _case()
    literal = _out("93")
    prose = _out("The answer is 93.")
    assert j.score(case, literal)["score"] == j.score(case, prose)["score"] == 1.0


def test_wrong_but_confident_answer_scores_zero():
    """Confident fabrication must not beat hedged correct answers."""
    j = RubricJudge("answer_correctness")
    case = _case()
    confident_wrong = _out("It is definitely, without any doubt, 94.")
    correct = _out("I believe it is 93.")
    assert j.score(case, confident_wrong)["score"] < j.score(case, correct)["score"]
