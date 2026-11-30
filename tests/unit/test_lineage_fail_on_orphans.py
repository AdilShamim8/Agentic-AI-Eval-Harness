import json

from agent_eval_harness.cli.app import main


def _orphan_run(tmp_path, name="r1"):
    runs = tmp_path / "runs"
    runs.mkdir(exist_ok=True)
    (runs / f"{name}.json").write_text(
        json.dumps(
            {
                "run_id": name,
                "benchmark": "react_basic",
                "config": {"case_selection": "n=8;sha=a"},
                "metrics": {"pass_rate": 0.5, "cases": 8},
            }
        ),
        encoding="utf-8",
    )
    return runs


def test_fail_on_orphans_exits_1(tmp_path):
    runs = _orphan_run(tmp_path)
    rc = main(
        ["lineage", "--runs", str(runs), "--baselines", str(tmp_path / "none"), "--fail-on-orphans"]
    )
    assert rc == 1


def test_default_stays_zero(tmp_path):
    runs = _orphan_run(tmp_path)
    rc = main(["lineage", "--runs", str(runs), "--baselines", str(tmp_path / "none")])
    assert rc == 0
