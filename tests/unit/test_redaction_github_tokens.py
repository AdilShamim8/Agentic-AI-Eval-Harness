"""Redaction: every GitHub token prefix class (ghp/gho/ghu/ghs/ghr)."""

from agent_eval_harness.security.redaction import redact_payload


def test_all_github_prefixes_redacted():
    for prefix in ("ghp_", "gho_", "ghu_", "ghs_", "ghr_"):
        token = prefix + "A" * 30
        clean, n = redact_payload(token)
        assert token not in clean
        assert n == 1


def test_short_github_token_not_redacted():
    clean, n = redact_payload("ghp_short")
    assert clean == "ghp_short"
    assert n == 0
