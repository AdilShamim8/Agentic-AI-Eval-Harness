"""CLI: lineage --json is parseable and carries the orphan set."""

import json

from agent_eval_harness.cli.app import main


def test_lineage_json(tmp_path, capsys):
    runs = tmp_path / "runs"
    runs.mkdir()
    (runs / "r1.json").write_text(
        json.dumps(
            {
                "run_id": "r1",
                "benchmark": "react_basic",
                "config": {"case_selection": "n=8;sha=a"},
                "metrics": {"pass_rate": 0.5, "cases": 8},
            }
        ),
        encoding="utf-8",
    )
    rc = main(["lineage", "--runs", str(runs), "--baselines", str(tmp_path / "none"), "--json"])
    assert rc == 0
    idx = json.loads(capsys.readouterr().out)
    assert idx["orphan_run_ids"] == ["r1"]
    assert idx["runs"][0]["run_id"] == "r1"
