"""Registry: list_benchmarks fields on the real registry dir."""

from pathlib import Path

from agent_eval_harness.registry.registry import list_benchmarks

REGISTRY = Path(__file__).resolve().parents[2] / "benchmarks"


def test_seven_benchmarks_with_fields():
    entries = list_benchmarks(str(REGISTRY))
    assert len(entries) == 7
    names = {e["name"] for e in entries}
    assert {"react_basic", "adversarial", "failure_recovery"} <= names
    for e in entries:
        assert e["pattern"] and e["version"] and e["dataset"]
        assert Path(e["source"]).is_file()
        assert e["description"] != "INVALID"
