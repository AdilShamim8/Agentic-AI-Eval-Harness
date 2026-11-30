"""CLI: info + report on a real run id, through the env-relocated runs dir."""

import json

from agent_eval_harness.cli.app import main


def _run(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("AEH_RUNS_DIR", str(tmp_path))
    assert main(["run", "--benchmark", "react_basic", "--limit", "2", "--json"]) == 0
    return json.loads(capsys.readouterr().out)["run_id"]


def test_info_and_report(monkeypatch, tmp_path, capsys):
    rid = _run(monkeypatch, tmp_path, capsys)
    capsys.readouterr()
    assert main(["info", rid]) == 0
    assert rid in capsys.readouterr().out
    assert main(["report", rid, "--format", "json"]) == 0
    assert rid in capsys.readouterr().out
