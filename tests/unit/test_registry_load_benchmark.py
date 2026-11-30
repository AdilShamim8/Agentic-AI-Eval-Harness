"""Registry: load_benchmark by name and by path; missing raises InfraError."""

from pathlib import Path

import pytest

from agent_eval_harness.core.errors import InfraError
from agent_eval_harness.registry.registry import load_benchmark

REGISTRY = str(Path(__file__).resolve().parents[2] / "benchmarks")


def test_load_by_name_and_path():
    bm = load_benchmark("react_basic", [REGISTRY])
    assert bm.name == "react_basic"
    direct = load_benchmark(f"{REGISTRY}/react_basic.yaml")
    assert direct.name == bm.name


def test_load_missing_raises_infra_error():
    with pytest.raises(InfraError):
        load_benchmark("no_such_benchmark_here", [REGISTRY])
