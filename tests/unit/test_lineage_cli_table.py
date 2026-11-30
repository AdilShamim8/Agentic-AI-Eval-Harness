"""CLI: agent-eval lineage prints the table and the orphan warning, exit 0."""

import json
import os

from agent_eval_harness.cli.app import main


def test_lineage_cli_exit_zero(tmp_path, capsys):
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
    rc = main(["lineage", "--runs", str(runs), "--baselines", str(tmp_path / "none")])
    assert rc == 0
    out = capsys.readouterr()
    assert "orphan" in out.out.lower()
