"""CLI: list subcommands exit 0 and mention their subjects."""

from agent_eval_harness.cli.app import main


def test_lists(capsys):
    for sub, needle in (
        ("benchmarks", "react_basic"),
        ("evaluators", "contains_all"),
        ("datasets", "react"),
    ):
        assert main(["list", sub]) == 0, sub
    out = capsys.readouterr().out
    assert "react_basic" in out and "contains_all" in out
