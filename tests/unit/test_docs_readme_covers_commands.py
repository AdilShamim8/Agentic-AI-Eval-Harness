"""Docs-coverage guard: README's CLI surface mentions every shipped command."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_readme_cli_surface_covers_new_commands():
    surface = (ROOT / "README.md").read_text(encoding="utf-8")
    for cmd in (
        "agent-eval claims",
        "agent-eval otlp",
        "agent-eval lineage",
        "agent-eval baseline",
        "agent-eval compare",
        "agent-eval regression",
    ):
        assert cmd in surface, f"README CLI surface lost: {cmd}"


def test_quickstart_go_further_covers_new_commands():
    text = (ROOT / "QUICKSTART.md").read_text(encoding="utf-8")
    for cmd in ("agent-eval lineage", "agent-eval claims", "agent-eval otlp"):
        assert cmd in text, f"QUICKSTART lost: {cmd}"
