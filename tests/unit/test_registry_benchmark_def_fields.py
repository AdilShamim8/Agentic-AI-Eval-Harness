"""Registry: BenchmarkDef loads with its documented identity fields."""

from pathlib import Path

from agent_eval_harness.registry.registry import load_benchmark

REGISTRY = str(Path(__file__).resolve().parents[2] / "benchmarks")


def test_benchmark_def_fields():
    bm = load_benchmark("failure_recovery", [REGISTRY])
    assert bm.name == "failure_recovery"
    assert bm.version
    assert bm.pattern
    assert bm.description
    assert bm.dataset_path
