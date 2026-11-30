"""CLI: claims --json is parseable and green on the real tree."""

import json
import os

from agent_eval_harness.cli.app import main


def test_claims_json(monkeypatch, capsys):
    monkeypatch.setenv("AEH_REPO_ROOT", os.getcwd())
    assert main(["claims", "--json", "--fast"]) == 0
    out = capsys.readouterr().out
    rep = json.loads(out)
    assert rep["summary"]["failed"] == 0
    assert rep["summary"]["total"] >= 13
