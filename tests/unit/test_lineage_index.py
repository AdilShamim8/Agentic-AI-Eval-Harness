"""Experiment lineage index (roadmap M3) — tests.

The lineage question: "this gate failed — which evidence is it comparing
against, and which runs are even comparable to that baseline?" These tests
pin the contract: links follow the gate's own comparability rules (benchmark
+ case-selection identity), orphans and corrupt files are surfaced, and the
index is always derived from the artifacts on disk.
"""

from __future__ import annotations

import json
import os

from agent_eval_harness.cli.app import cmd_lineage, main
from agent_eval_harness.regression.lineage import build_lineage_index


def _write_json(path: str, payload: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh)


def _run(run_id: str, benchmark: str, rate: float, selection: str = "n=56;sha=abc") -> dict:
    return {
        "run_id": run_id,
        "benchmark": benchmark,
        "recorded_at": "2026-11-30T00:00:00+0000",
        "ablation": "full",
        "seed": 20260912,
        "config": {"case_selection": selection, "seed": 20260912},
        "metrics": {"pass_rate": rate, "cases": 56},
    }


def _baseline(
    name: str, benchmark: str, rate: float, selection: str, author: str = "alice"
) -> dict:
    return {
        "name": name,
        "benchmark": benchmark,
        "run_id": f"run-{name}",
        "author": author,
        "created_at": "2026-11-30T00:00:00+0000",
        "metrics": {"pass_rate": rate, "cases": 56, "case_selection": selection},
        "versions": {},
    }


def test_lineage_links_comparable_runs_and_flags_orphans(tmp_path):
    runs = str(tmp_path / "runs")
    bases = str(tmp_path / "baselines")
    _write_json(os.path.join(runs, "r1.json"), _run("r1", "react_basic", 0.85))
    _write_json(os.path.join(runs, "r2.json"), _run("r2", "react_basic", 0.86))
    # same benchmark, different selection — NOT comparable evidence
    _write_json(
        os.path.join(runs, "r3.json"), _run("r3", "react_basic", 0.9, selection="n=8;sha=def")
    )
    # different benchmark entirely — orphan by definition
    _write_json(os.path.join(runs, "r4.json"), _run("r4", "swarm_basic", 0.8))
    _write_json(
        os.path.join(bases, "main.json"), _baseline("main", "react_basic", 0.85, "n=56;sha=abc")
    )

    idx = build_lineage_index(runs, bases)
    assert idx["links"][0]["baseline"] == "main"
    assert idx["links"][0]["comparable_run_ids"] == ["r1", "r2"]
    assert sorted(idx["orphan_run_ids"]) == ["r3", "r4"]


def test_lineage_surfaces_corrupt_files_without_stopping(tmp_path):
    runs = str(tmp_path / "runs")
    bases = str(tmp_path / "baselines")
    os.makedirs(bases, exist_ok=True)
    _write_json(os.path.join(runs, "good.json"), _run("good", "react_basic", 0.85))
    with open(os.path.join(runs, "bad.json"), "w", encoding="utf-8") as fh:
        fh.write("{not json")
    with open(os.path.join(bases, "broken.json"), "w", encoding="utf-8") as fh:
        fh.write("{not json")
    idx = build_lineage_index(runs, bases)
    assert any(r["run_id"] == "bad" and "error" in r for r in idx["runs"])
    assert any(b["name"] == "broken" and "error" in b for b in idx["baselines"])
    assert any(r["run_id"] == "good" and "error" not in r for r in idx["runs"])


def test_lineage_empty_dirs_degrade_cleanly(tmp_path):
    idx = build_lineage_index(str(tmp_path / "none"), str(tmp_path / "none2"))
    # runs_dir/baselines_dir are POSIX-normalized by design (forward slashes,
    # no backslashes — the repo's machine-readable-path convention, see
    # test_env_paths); compare against the normalized form so the assertion
    # holds on Windows too, where str(tmp_path) uses backslashes.
    assert idx == {
        "runs_dir": str(tmp_path / "none").replace("\\", "/"),
        "baselines_dir": str(tmp_path / "none2").replace("\\", "/"),
        "baselines": [],
        "runs": [],
        "links": [],
        "orphan_run_ids": [],
    }


def test_cli_lineage_table_and_orphan_warning(tmp_path, capsys):
    runs = str(tmp_path / "runs")
    bases = str(tmp_path / "baselines")
    _write_json(os.path.join(runs, "r1.json"), _run("r1", "react_basic", 0.85))
    _write_json(os.path.join(runs, "rX.json"), _run("rX", "map_reduce_basic", 0.7))
    _write_json(
        os.path.join(bases, "main.json"), _baseline("main", "react_basic", 0.85, "n=56;sha=abc")
    )

    class _Args:
        def __init__(self, runs_dir: str, baselines_dir: str):
            self.runs = runs_dir
            self.baselines = baselines_dir
            self.json = False

    rc = cmd_lineage(_Args(runs, bases))
    captured = capsys.readouterr()
    assert rc == 0
    assert "Lineage" in captured.out
    assert "main" in captured.out and "r1"[:12] in captured.out
    assert "orphan run(s)" in captured.out
    assert "rX" in captured.err


def test_cli_main_wires_lineage(tmp_path, monkeypatch):
    monkeypatch.setenv("AEH_RUNS_DIR", str(tmp_path / "runs"))
    monkeypatch.setenv("AEH_BASELINES_DIR", str(tmp_path / "bases"))
    assert main(["lineage", "--json"]) == 0
