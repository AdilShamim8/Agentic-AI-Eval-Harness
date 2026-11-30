"""Docs: every `make X` mentioned in README/QUICKSTART is a real target."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_make_targets_exist():
    targets = set(
        re.findall(r"^([a-z][a-z0-9-]*):", (ROOT / "Makefile").read_text(encoding="utf-8"), re.M)
    )
    for doc in ("README.md", "QUICKSTART.md"):
        mentioned = set(
            re.findall(r"make ([a-z][a-z0-9-]*)", (ROOT / doc).read_text(encoding="utf-8"))
        )
        missing = mentioned - targets
        assert not missing, f"{doc} mentions make targets that do not exist: {missing}"
