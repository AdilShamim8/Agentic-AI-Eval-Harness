"""Community files: the templates that make escalation one click stay present."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_community_files_present():
    expected = [
        ".github/PULL_REQUEST_TEMPLATE.md",
        ".github/ISSUE_TEMPLATE/bug_report.md",
        ".github/ISSUE_TEMPLATE/feature_request.md",
        ".github/ISSUE_TEMPLATE/runbook_escalation.md",
        ".github/ISSUE_TEMPLATE/config.yml",
        ".github/CODEOWNERS",
        ".github/dependabot.yml",
        "CONTRIBUTING.md",
    ]
    for rel in expected:
        p = ROOT / rel
        assert p.is_file(), rel
        assert p.stat().st_size > 50, rel


def test_codeowners_names_owner():
    text = (ROOT / ".github" / "CODEOWNERS").read_text(encoding="utf-8")
    assert "@AdilShamim8" in text
