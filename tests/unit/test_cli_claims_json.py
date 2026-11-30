"""CLI: claims --json is parseable and green on the real tree."""

import json

from agent_eval_harness.cli.app import main
from agent_eval_harness.reporting.claims import _repo_root


def test_claims_json(monkeypatch, capsys):
    # walk-up root resolution, never cwd: the clean-room release validator
    # runs this suite from another cwd (caught by validate-release step 4)
    monkeypatch.setenv("AEH_REPO_ROOT", str(_repo_root()))
    assert main(["claims", "--json", "--fast"]) == 0
    out = capsys.readouterr().out
    rep = json.loads(out)
    assert rep["summary"]["failed"] == 0
    assert rep["summary"]["total"] >= 13
