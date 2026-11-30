"""Redaction: AWS access key IDs (AKIA + 16 uppercase)."""

from agent_eval_harness.security.redaction import redact_payload


def test_aws_key_redacted():
    clean, n = redact_payload("key AKIAIOSFODNN7EXAMPLE end")
    assert "AKIAIOSFODNN7EXAMPLE" not in clean
    assert n == 1


def test_aws_key_lowercase_not_redacted():
    # the pattern is uppercase-only; lowercase is not an AWS key shape
    clean, n = redact_payload("akia0123456789abcdef")
    assert clean == "akia0123456789abcdef"
    assert n == 0
