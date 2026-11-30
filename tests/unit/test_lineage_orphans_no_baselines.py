"""Lineage: runs with no baselines at all — everything is an orphan, loudly."""

import json
import os

from agent_eval_harness.regression.lineage import build_lineage_index


def _run(run_id, benchmark):
    return {
        "run_id": run_id,
        "benchmark": benchmark,
        "recorded_at": "t",
        "config": {"case_selection": "n=8;sha=x"},
        "metrics": {"pass_rate": 0.5, "cases": 8},
    }


def test_orphans_reported_when_no_baselines(tmp_path):
    runs = tmp_path / "runs"
    runs.mkdir()
    for rid, bench in (("r1", "react_basic"), ("r2", "swarm_basic")):
        (runs / f"{rid}.json").write_text(json.dumps(_run(rid, bench)), encoding="utf-8")
    idx = build_lineage_index(str(runs), str(tmp_path / "no-baselines"))
    assert idx["links"] == []
    assert sorted(idx["orphan_run_ids"]) == ["r1", "r2"]
    assert len(idx["runs"]) == 2
