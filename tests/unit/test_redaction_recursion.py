"""Redaction: recursion through dicts, lists, and tuples counts every match."""

from agent_eval_harness.security.redaction import redact_payload


def test_recurses_and_counts():
    obj = {
        "outer": ["sk-abcdefghijklmnop", {"inner": "ghp_" + "A" * 25}],
        "keep": "not a secret",
    }
    clean, n = redact_payload(obj)
    assert "sk-abcdefghijklmnop" not in json.dumps(clean)
    assert "A" * 25 not in json.dumps(clean)
    assert n == 2
    assert clean["keep"] == "not a secret"


def test_non_string_scalars_pass_through():
    clean, n = redact_payload({"n": 5, "f": 0.5, "b": True, "none": None})
    assert clean == {"n": 5, "f": 0.5, "b": True, "none": None}
    assert n == 0


import json
