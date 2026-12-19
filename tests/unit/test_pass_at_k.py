"""pass^k reliability metric (tau-bench) — table-driven tests."""

from agent_eval_harness.runner.experiments import pass_at_k


class _V:  # verdict stub
    def __init__(self, case_id, passed):
        self.case_id = case_id
        self.passed = passed


class _R:  # record stub
    def __init__(self, verdicts, rate):
        self.verdicts = verdicts
        self.pass_rate = rate


def test_pass_at_k_all_consistent():
    r1 = _R([_V("a", True), _V("b", True)], 1.0)
    r2 = _R([_V("a", True), _V("b", True)], 1.0)
    out = pass_at_k([r1, r2])
    assert out["k"] == 2
    assert out["pass_k"] == 1.0
    assert out["mean_pass_rate"] == 1.0
    assert out["per_case_success_rate"] == {"a": 1.0, "b": 1.0}


def test_pass_at_k_flaky_case_drops():
    # case b fails in ONE of two trials -> pass^2 excludes it, mean does not
    r1 = _R([_V("a", True), _V("b", True)], 0.5)
    r2 = _R([_V("a", True), _V("b", False)], 0.5)
    out = pass_at_k([r1, r2])
    assert out["pass_k"] == 0.5  # a passes both; b does not
    assert out["mean_pass_rate"] == 0.5  # mean hides the flake
    assert out["per_case_success_rate"] == {"a": 1.0, "b": 0.5}


def test_pass_at_k_hand_computed():
    # 4 trials, cases: a (all pass), b (3/4), c (1/4)
    recs = [
        _R([_V("a", True), _V("b", True), _V("c", True)], 1.0),
        _R([_V("a", True), _V("b", True), _V("c", False)], 2 / 3),
        _R([_V("a", True), _V("b", True), _V("c", False)], 2 / 3),
        _R([_V("a", True), _V("b", False), _V("c", False)], 1 / 3),
    ]
    out = pass_at_k(recs)
    assert out["pass_k"] == round(1 / 3, 4)  # only a passes all 4
    assert out["per_case_success_rate"]["b"] == 0.75
    assert out["per_case_success_rate"]["c"] == 0.25


def test_pass_at_k_empty_and_partial_k():
    assert pass_at_k([]) == {"k": 0, "pass_k": None, "per_case": {}}
    r1 = _R([_V("a", True)], 1.0)
    r2 = _R([_V("a", False)], 0.0)
    out = pass_at_k([r1, r2], k=1)  # only first trial counted
    assert out["pass_k"] == 1.0


def test_missing_case_in_one_trial_counts_as_failure():
    # a missing verdict in trial 2 is NOT an implicit pass
    r1 = _R([_V("a", True), _V("b", True)], 1.0)
    r2 = _R([_V("a", True)], 0.5)  # b absent
    out = pass_at_k([r1, r2])
    assert out["pass_k"] == 0.5  # b: 1/2 trials (short list = not all-pass)
