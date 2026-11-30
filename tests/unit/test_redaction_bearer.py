"""Redaction: Authorization bearer headers never survive export."""

from agent_eval_harness.security.redaction import redact_payload


def test_bearer_redacted():
    for bearer in (
        "Bearer abcdefghijklmnop",
        "bearer zyxwvutsrqponmlk.1.2",
        "Bearer a-b_c.d-e_1234567890",
    ):
        clean, n = redact_payload(bearer)
        assert "REDACTED" in clean
        assert n == 1


def test_bearer_short_value_not_redacted():
    clean, n = redact_payload("Bearer abc")
    assert clean == "Bearer abc"
    assert n == 0
