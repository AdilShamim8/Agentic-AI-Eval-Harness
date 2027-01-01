"""Examples: the pytest-bridge example stays a valid, runnable-looking kit."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EX = ROOT / "examples" / "pytest_bridge"


def test_example_kit_present():
    conf = (EX / "conftest.py").read_text(encoding="utf-8")
    # the guarded registration: only registers when the entry point is absent
    # (double-registration aborts pytest when the package is installed)
    assert 'hasplugin("agent_eval")' in conf
    assert "agent_eval_harness.pytest_plugin" in conf
    test = (EX / "test_react_eval.py").read_text(encoding="utf-8")
    assert "eval_case" in test and "react_basic" in test
    assert (EX / "README.md").is_file()
