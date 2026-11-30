"""Security: redaction is idempotent — no double-wrapping of markers."""

from agent_eval_harness.security.redaction import redact_payload


def test_idempotent():
    once, n1 = redact_payload({"k": "sk-abcdefghijklmnop"})
    twice, n2 = redact_payload(once)
    assert once == twice
    assert n2 == 0  # the marker itself is not secret-shaped
