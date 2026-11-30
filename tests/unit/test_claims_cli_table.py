"""Claims: human table mode exits 0 on the real tree."""

import os

from agent_eval_harness.cli.app import main


def test_table_mode(monkeypatch):
    monkeypatch.setenv("AEH_REPO_ROOT", os.getcwd())
    assert main(["claims", "--fast"]) == 0
