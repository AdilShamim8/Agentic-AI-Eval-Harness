"""Lineage: selection identity prefers metrics over config (same rule as the gate)."""

import json

from agent_eval_harness.regression.lineage import _selection_identity


def test_metrics_wins_over_config():
    assert (
        _selection_identity({"case_selection": "n=8;sha=a"}, {"case_selection": "n=9;sha=b"})
        == "n=8;sha=a"
    )


def test_config_used_when_metrics_silent():
    assert _selection_identity({}, {"case_selection": "n=9;sha=b"}) == "n=9;sha=b"


def test_falls_back_to_case_count():
    assert _selection_identity({"cases": 56}, {}) == "n=56"
    assert _selection_identity({}, {}) == "unknown"
