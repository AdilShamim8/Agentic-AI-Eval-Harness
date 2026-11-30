"""CLI: an unknown subcommand is a usage error (exit 2), never a crash."""

import pytest

from agent_eval_harness.cli.app import main


def test_unknown_command_exits_2():
    with pytest.raises(SystemExit) as exc:
        main(["definitely-not-a-command"])
    assert exc.value.code == 2
