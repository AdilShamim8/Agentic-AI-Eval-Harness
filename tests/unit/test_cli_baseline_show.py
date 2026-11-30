"""CLI: baseline show prints the record as parseable JSON."""

from pathlib import Path

from agent_eval_harness.cli.app import main

BASES = str(Path(__file__).resolve().parents[2] / "evals" / "baselines")


def test_show_json(capsys):
    assert main(["baseline", "show", "main", "--baselines", BASES]) == 0
    import json

    d = json.loads(capsys.readouterr().out)
    assert d["name"] == "main"
    assert d["metrics"]["pass_rate"] > 0
