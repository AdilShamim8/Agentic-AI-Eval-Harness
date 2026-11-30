"""Docs: the README test count equals the claims registry pin and reality.

INC-12's lesson, applied forward: the claims registry checks the
registry constant against the collected count, but nothing checked the
README's spoken number — this pins all three to one another. Add a test,
sync three numbers, all in the same commit (the engine does it)."""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_readme_count_matches_registry_and_reality():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    m = re.search(r"tests/\s+(\d+) tests:", readme)
    assert m, "README repo map lost its test-count line"
    spoken = int(m.group(1))
    from agent_eval_harness.reporting.claims import TESTS_COLLECTED

    assert spoken == TESTS_COLLECTED
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=180,
    )
    actual = int(re.search(r"(\d+) tests collected", proc.stdout + proc.stderr).group(1))
    assert spoken == actual == TESTS_COLLECTED
