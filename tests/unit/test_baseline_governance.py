"""Baseline governance (roadmap M2) — tests for list / show / save / diff.

Baselines are the reference evidence every gate compares against; these
tests pin the governance contract: attribution is recorded, listing surfaces
corrupt files instead of hiding them, and a re-baseline diff refuses to
present incomparable evidence as a quality change.
"""

from __future__ import annotations

import json
import os

from agent_eval_harness.cli.app import cmd_baseline, main
from agent_eval_harness.core.schemas import BaselineRecord, RunRecord
from agent_eval_harness.regression.engine import load_baseline
from agent_eval_harness.regression.governance import diff_baselines, list_baselines
from agent_eval_harness.runner.runner import save_baseline


def _run_record(name: str, benchmark: str, rate: float) -> RunRecord:
    return RunRecord(
        run_id=f"run-{name}",
        benchmark=benchmark,
        benchmark_version="1.0",
        agent="builtin:react",
        agent_pattern="react",
        seed=20260912,
        ablation="full",
        versions={
            "dataset": {"revision": "deadbeef"},
            "evaluator": {"revision": "task_checks,tool_selection"},
        },
        config={"case_selection": "n=56;sha=abc123"},
        verdicts=[],
        metrics={
            "pass_rate": rate,
            "cases": 56,
            "per_evaluator": {"task_checks": {"pass_rate": rate}},
        },
        recorded_at="2026-11-30T00:00:00+0000",
        events_path="",
        command="",
    )


def _baseline(name: str, benchmark: str, rate: float, author: str = "ops") -> BaselineRecord:
    return BaselineRecord(
        name=name,
        run_id=f"run-{name}",
        benchmark=benchmark,
        created_at="2026-11-30T00:00:00+0000",
        metrics={
            "pass_rate": rate,
            "cases": 56,
            "case_selection": "n=56;sha=abc123",
            "per_evaluator": {"task_checks": {"pass_rate": rate}},
        },
        versions={
            "dataset": {"revision": "deadbeef"},
            "evaluator": {"revision": "task_checks,tool_selection"},
        },
        author=author,
    )


def test_save_baseline_records_author_roundtrip(tmp_path):
    path = save_baseline(
        _run_record("v1", "react_basic", 0.85), "v1", out_dir=str(tmp_path), author="alice"
    )
    assert os.path.isfile(path)
    loaded = load_baseline("v1", baselines_dir=str(tmp_path))
    assert loaded.author == "alice"
    assert loaded.run_id == "run-v1"


def test_list_baselines_sorted_and_surfaces_corrupt(tmp_path):
    save_baseline(_run_record("b2", "react_basic", 0.9), "b2", out_dir=str(tmp_path))
    save_baseline(_run_record("a1", "swarm_basic", 0.8), "a1", out_dir=str(tmp_path), author="bob")
    with open(os.path.join(tmp_path, "broken.json"), "w", encoding="utf-8") as fh:
        fh.write("{not json")
    entries = list_baselines(str(tmp_path))
    names = [e["name"] for e in entries]
    assert names == ["a1", "b2", "broken"]
    by_name = {e["name"]: e for e in entries}
    assert by_name["a1"]["author"] == "bob"
    assert by_name["a1"]["pass_rate"] == 0.8
    assert by_name["a1"]["benchmark"] == "swarm_basic"
    assert "error" in by_name["broken"]


def test_diff_compatible_baselines_shows_deltas():
    a = _baseline("v1", "react_basic", 0.80)
    b = _baseline("v2", "react_basic", 0.86)
    d = diff_baselines(a, b)
    assert d["comparable"] is True
    assert d["compatibility_problems"] == []
    assert d["overall"]["delta"] == 0.06
    assert any(e["evaluator"] == "task_checks" and e["delta"] == 0.06 for e in d["per_evaluator"])


def test_diff_incompatible_baselines_flags_and_still_reports():
    a = _baseline("v1", "react_basic", 0.80)
    b = _baseline("v2", "swarm_basic", 0.86)  # different benchmark + dataset
    d = diff_baselines(a, b)
    assert d["comparable"] is False
    kinds = " | ".join(d["compatibility_problems"])
    assert "benchmark" in kinds
    # deltas still visible, but the verdict refuses to call it a change
    assert d["overall"]["delta"] == 0.06


class _Args:
    def __init__(self, **kw):
        self.action = kw.get("action")
        self.name = kw.get("name")
        self.baselines = kw.get("baselines")
        self.run = kw.get("run")
        self.runs = kw.get("runs")
        self.notes = kw.get("notes")
        self.author = kw.get("author")
        self.baseline_a = kw.get("baseline_a")
        self.baseline_b = kw.get("baseline_b")
        self.json = False


def test_cli_baseline_save_list_show_diff(tmp_path, capsys):
    runs = tmp_path / "runs"
    runs.mkdir()
    run = {
        "run_id": "r1",
        "benchmark": "react_basic",
        "recorded_at": "2026-11-30T01:00:00+0000",
        "metrics": {"pass_rate": 0.85, "cases": 56, "per_evaluator": {}},
        "config": {},
        "versions": {},
    }
    with open(runs / "r1.json", "w", encoding="utf-8") as fh:
        json.dump(run, fh)

    rc = cmd_baseline(
        _Args(
            action="save",
            name="main_v2",
            run="r1",
            runs=str(runs),
            baselines=str(tmp_path),
            author="alice",
            notes="re-baseline after fix X",
        )
    )
    out = capsys.readouterr().out
    assert rc == 0 and "main_v2" in out and "alice" in out

    rc = cmd_baseline(_Args(action="list", baselines=str(tmp_path)))
    out = capsys.readouterr().out
    assert rc == 0 and "main_v2" in out and "alice" in out

    rc = cmd_baseline(_Args(action="show", name="main_v2", baselines=str(tmp_path)))
    shown = json.loads(capsys.readouterr().out)
    assert rc == 0 and shown["author"] == "alice" and shown["run_id"] == "r1"

    # a second, identical-selection baseline -> diff is comparable
    run["run_id"] = "r2"
    run["metrics"]["pass_rate"] = 0.90
    with open(runs / "r2.json", "w", encoding="utf-8") as fh:
        json.dump(run, fh)
    cmd_baseline(
        _Args(
            action="save",
            name="cand",
            run="r2",
            runs=str(runs),
            baselines=str(tmp_path),
            author="bob",
        )
    )
    capsys.readouterr()
    rc = cmd_baseline(
        _Args(action="diff", baseline_a="main_v2", baseline_b="cand", baselines=str(tmp_path))
    )
    out = capsys.readouterr().out
    assert rc == 0 and "Baseline diff" in out


def test_cli_baseline_diff_incompatible_exits_1(tmp_path, capsys):
    save_baseline(_run_record("v1", "react_basic", 0.8), "v1", out_dir=str(tmp_path))
    save_baseline(_run_record("v2", "swarm_basic", 0.86), "v2", out_dir=str(tmp_path))
    rc = cmd_baseline(
        _Args(action="diff", baseline_a="v1", baseline_b="v2", baselines=str(tmp_path))
    )
    captured = capsys.readouterr()
    assert rc == 1
    assert "NOT COMPARABLE" in captured.err


def test_cli_main_wires_baseline_subcommand(tmp_path, monkeypatch):
    monkeypatch.setenv("AEH_BASELINES_DIR", str(tmp_path))
    monkeypatch.setenv("AEH_RUNS_DIR", str(tmp_path / "runs"))
    rc = main(["baseline", "list"])
    assert rc == 0
