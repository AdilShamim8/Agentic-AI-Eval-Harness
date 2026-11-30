"""Redaction: the OpenAI-key pattern — variants that must and must not match."""

from agent_eval_harness.security.redaction import redact_payload


def test_openai_key_redacted():
    for value in (
        "sk-abcdefghijklmnop",
        "prefix sk-abcdefghijklmnop1234 suffix",
        "sk-a_b-cD9_E2f-1ghijk",
    ):
        clean, n = redact_payload(value)
        assert "REDACTED" in clean
        assert n >= 1


def test_short_openai_key_not_redacted():
    # under the 16-char minimum it is not a credential-shaped string
    clean, n = redact_payload("sk-abc")
    assert clean == "sk-abc"
    assert n == 0
