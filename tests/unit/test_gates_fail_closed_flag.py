"""Gates: pass_on_insufficient is false — inconclusive fails CI (D-05)."""

import yaml
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_fail_closed():
    g = yaml.safe_load((ROOT / "configs" / "gates.yaml").read_text(encoding="utf-8"))
    assert g["pass_on_insufficient"] is False
    assert g["default"]["min_cases_for_gate"] == 10
