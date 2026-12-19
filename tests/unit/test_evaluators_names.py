"""Evaluators: registry is complete, unique, and includes the known anchors."""

from agent_eval_harness.evaluators import available_evaluators


def test_registry_shape():
    names = available_evaluators()
    assert len(names) == 21
    assert len(set(names)) == 21
    assert "contains_all" in names
    assert "state_success" in names
    assert all(isinstance(n, str) and n for n in names)
