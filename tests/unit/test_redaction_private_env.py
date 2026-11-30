"""Redaction: PRIVATE_ENV=style assignments in exported strings."""

from agent_eval_harness.security.redaction import redact_payload


def test_env_assignment_redacted():
    for text in ("MYAPP_SECRET=abcdefghijklmnop", "OPENAI_API_KEY=sk-abcdefghijklmnop"):
        clean, n = redact_payload(text)
        assert "REDACTED" in clean
        assert n >= 1


def test_env_without_value_not_redacted():
    clean, n = redact_payload("MYAPP_SECRET=")
    assert clean == "MYAPP_SECRET="
    assert n == 0
