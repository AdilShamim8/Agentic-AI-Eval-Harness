"""Claims: human table mode exits 0 on the real tree."""

from agent_eval_harness.cli.app import main
from agent_eval_harness.reporting.claims import _repo_root


def test_table_mode(monkeypatch):
    # resolve the tree the way the registry does (walk-up), never cwd: the
    # clean-room release validator runs this suite from another cwd
    monkeypatch.setenv("AEH_REPO_ROOT", str(_repo_root()))
    assert main(["claims", "--fast"]) == 0
