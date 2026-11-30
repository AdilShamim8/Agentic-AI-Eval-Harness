"""Docs: the changelog keeps its structure — sections with substance."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_unreleased_2026_11_section_exists():
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## Unreleased — 2026-11-30 roadmap follow-ups" in text
    assert "### Added" in text
    assert "### Fixed" in text


def test_every_section_has_a_body():
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    parts = re.split(r"^## ", text, flags=re.M)[1:]
    assert len(parts) >= 5
    for part in parts:
        assert len(part.strip().splitlines()) > 3, part.splitlines()[0]
