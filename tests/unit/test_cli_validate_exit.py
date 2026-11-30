"""CLI: agent-eval validate is green on the committed tree."""

from agent_eval_harness.cli.app import main


def test_validate(capsys):
    assert main(["validate"]) == 0
    assert "VALID" in capsys.readouterr().out.upper()
