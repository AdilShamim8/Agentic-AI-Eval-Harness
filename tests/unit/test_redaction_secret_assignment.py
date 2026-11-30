"""Reduction: secret-shaped assignments (api_key/token/password = value)."""

from agent_eval_harness.security.redaction import redact_payload


def test_secret_assignments_redacted():
    for text in (
        'api_key = "abcdefghijklmnop"',
        "token: 'qrstuvwxyz12345678'",
        'password="ABCDEFGHIJKL1234"',
        "user token: 12345678901234",
    ):
        clean, n = redact_payload(text)
        assert "REDACTED" in clean
        assert n >= 1


def test_short_assignment_value_not_redacted():
    clean, n = redact_payload("api_key: short")
    assert clean == "api_key: short"
    assert n == 0
