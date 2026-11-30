"""Example: run a benchmark as a pytest test, gated by your own threshold."""

from agent_eval_harness.pytest_plugin import eval_case


def test_react_gate(eval_case):
    # Fails the pytest run when react_basic drops below 0.7 pass rate.
    assert eval_case("react_basic", limit=8, gate=True) >= 0.7


def test_react_smoke(eval_case):
    # Ungated smoke: just exercise the golden cases.
    assert eval_case("react_basic", limit=4) >= 0.0
