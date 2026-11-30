"""Security: scrub_text counts every match, not just the first."""

from agent_eval_harness.security.redaction import scrub_text


def test_multiple_matches_counted():
    text = "one sk-abcdefghijklmnop two sk-qrstuvwxyz123456 done"
    clean, n = scrub_text(text)
    assert n == 2
    assert "sk-" not in clean.replace("sk-REDACTED", "")
    assert clean.count("REDACTED") == 2


def test_non_string_passthrough():
    assert scrub_text("") == ("", 0)
    assert scrub_text("clean text") == ("clean text", 0)
