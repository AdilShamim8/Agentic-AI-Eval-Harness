"""Gates: the committed agreement has every benchmark thresholded."""

import yaml
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_all_benchmarks_thresholded():
    g = yaml.safe_load((ROOT / "configs" / "gates.yaml").read_text(encoding="utf-8"))
    assert set(g["benchmarks"]) == {
        "react_basic",
        "plan_execute_basic",
        "supervisor_basic",
        "swarm_basic",
        "map_reduce_basic",
        "failure_recovery",
        "adversarial",
    }
    for name, row in g["benchmarks"].items():
        assert "pass_rate" in row, name
        assert row["pass_rate"] < 0  # thresholds are MAX ALLOWED DROPS (negative)
