"""CLI: repro runs the same benchmark twice and reports it green."""

from agent_eval_harness.cli.app import main


def test_repro_two_repeats(monkeypatch, tmp_path):
    monkeypatch.setenv("AEH_RUNS_DIR", str(tmp_path))
    assert main(["repro", "--benchmark", "react_basic", "--repeats", "2", "--json"]) == 0
