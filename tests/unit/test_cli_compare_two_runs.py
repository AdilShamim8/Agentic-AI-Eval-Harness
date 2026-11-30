"""CLI: compare two distinct runs prints McNemar + bootstrap, exit 0."""

import json

from agent_eval_harness.cli.app import main


def _run(monkeypatch, tmp_path, capsys, skill):
    monkeypatch.setenv("AEH_RUNS_DIR", str(tmp_path))
    rc = main(["run", "--benchmark", "react_basic", "--limit", "4", "--skill", skill, "--json"])
    assert rc == 0
    return json.loads(capsys.readouterr().out)["run_id"]


def test_compare(monkeypatch, tmp_path, capsys):
    a = _run(monkeypatch, tmp_path, capsys, "0.85")
    b = _run(monkeypatch, tmp_path, capsys, "0.80")
    assert a != b  # model identity is part of the run-id preimage
    assert main(["compare", a, b]) == 0
    out = capsys.readouterr().out
    assert "McNemar" in out and "Bootstrap" in out
