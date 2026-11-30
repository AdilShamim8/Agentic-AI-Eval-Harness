"""Concepts: the README's spoken count matches the directory."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_readme_concept_count_matches_dir():
    n = len(list((ROOT / "docs" / "concepts").glob("*.md")))
    m = re.search(r"(\d+) concept docs", (ROOT / "README.md").read_text(encoding="utf-8"))
    assert m, "README lost its concept-docs count"
    assert int(m.group(1)) == n
