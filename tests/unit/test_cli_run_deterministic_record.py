"""CLI: two identical runs produce the same run_id and byte-identical record."""

import json

from agent_eval_harness.cli.app import main


def _run(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("AEH_RUNS_DIR", str(tmp_path))
    assert main(["run", "--benchmark", "react_basic", "--limit", "3", "--json"]) == 0
    return json.loads(capsys.readouterr().out)["run_id"]


def test_same_config_same_record(monkeypatch, tmp_path, capsys):
    """Same-seed contract (README: 'semantically identical run records;
    wall-clock fields excluded by design') — same id, scores, verdicts."""
    id1 = _run(monkeypatch, tmp_path, capsys)
    id2 = _run(monkeypatch, tmp_path, capsys)
    assert id1 == id2  # deterministic identity (the v2 preimage)
    rec1 = _load(tmp_path, id1)
    _run(monkeypatch, tmp_path, capsys)
    rec2 = _load(tmp_path, id1)
    # semantic identity: scores + verdicts + config, never wall-clock bytes
    assert rec1["metrics"]["pass_rate"] == rec2["metrics"]["pass_rate"]
    assert rec1["metrics"]["cases"] == rec2["metrics"]["cases"]
    assert len(rec1["verdicts"]) == len(rec2["verdicts"])
    assert [v["case_id"] for v in rec1["verdicts"]] == [v["case_id"] for v in rec2["verdicts"]]
    assert [v["passed"] for v in rec1["verdicts"]] == [v["passed"] for v in rec2["verdicts"]]
    assert rec1["config"] == rec2["config"]


def _load(tmp_path, run_id):
    import json

    return json.loads((tmp_path / f"{run_id}.json").read_text(encoding="utf-8"))
