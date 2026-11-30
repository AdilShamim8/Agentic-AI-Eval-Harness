"""Experiment lineage index (roadmap M3) — link runs ↔ baselines ↔ comparability.

The lineage question an operator actually asks mid-incident is: "this gate
failed — which evidence is it comparing against, and which runs are even
comparable to that baseline?" Answering it used to require grepping JSON
files by hand. This module builds the queryable index from the artifacts on
disk:

- every baseline: name, benchmark, immutable run_id, author, sample identity
- every run: run_id, benchmark, seed, ablation, selection digest, pass rate
- the LINK: which runs are comparable to which baseline — same benchmark and
  same case-selection identity, the same rules the regression gate enforces
  (see regression/engine._compatibility_problems). A run that shares only a
  benchmark but not a selection is NOT linked; a run with no comparable
  baseline is reported as an orphan so it is visible rather than forgotten.

The index is derived state: it is never persisted by this module (callers
decide — the CLI prints it; a report can embed it), so it can never drift
from the records it indexes. Scan cost is O(runs + baselines), milliseconds
at current counts.
"""

from __future__ import annotations

import json
import os
from typing import Any

from agent_eval_harness.core.paths import default_baselines_dir, default_runs_dir


def _selection_identity(metrics: dict[str, Any], config: dict[str, Any]) -> str:
    sel = metrics.get("case_selection") or config.get("case_selection")
    if sel:
        return str(sel)
    n = metrics.get("cases")
    return f"n={n}" if n is not None else "unknown"


def _scan_records(runs_dir: str) -> list[dict[str, Any]]:
    """Lightweight scan of run records — identity fields only, no verdicts.

    Corrupt files surface as entries with an ``error`` key; they never stop
    the scan (an operator needs the index MORE when files are broken)."""
    out: list[dict[str, Any]] = []
    if not os.path.isdir(runs_dir):
        return out
    for fname in sorted(os.listdir(runs_dir)):
        if not fname.endswith(".json") or fname.endswith(".events.json"):
            continue
        run_id = fname[: -len(".json")]
        try:
            with open(os.path.join(runs_dir, fname), encoding="utf-8") as fh:
                d = json.load(fh)
        except (OSError, ValueError) as exc:
            out.append({"run_id": run_id, "error": f"unreadable: {exc}"})
            continue
        metrics = d.get("metrics", {})
        config = d.get("config", {})
        out.append(
            {
                "run_id": d.get("run_id", run_id),
                "benchmark": d.get("benchmark", ""),
                "recorded_at": d.get("recorded_at", ""),
                "seed": config.get("seed", d.get("seed")),
                "ablation": d.get("ablation", "full"),
                "cases": metrics.get("cases"),
                "pass_rate": metrics.get("pass_rate"),
                "selection": _selection_identity(metrics, config),
            }
        )
    return out


def build_lineage_index(
    runs_dir: str | None = None, baselines_dir: str | None = None
) -> dict[str, Any]:
    """One queryable index: baselines, runs, and their comparability links."""
    runs_dir = runs_dir or default_runs_dir()
    baselines_dir = baselines_dir or default_baselines_dir()

    baselines: list[dict[str, Any]] = []
    if os.path.isdir(baselines_dir):
        for fname in sorted(os.listdir(baselines_dir)):
            if not fname.endswith(".json"):
                continue
            name = fname[: -len(".json")]
            try:
                with open(os.path.join(baselines_dir, fname), encoding="utf-8") as fh:
                    d = json.load(fh)
            except (OSError, ValueError) as exc:
                baselines.append({"name": name, "error": f"unreadable: {exc}"})
                continue
            metrics = d.get("metrics", {})
            baselines.append(
                {
                    "name": d.get("name", name),
                    "benchmark": d.get("benchmark", ""),
                    "run_id": d.get("run_id", ""),
                    "author": d.get("author", ""),
                    "created_at": d.get("created_at", ""),
                    "cases": metrics.get("cases"),
                    "pass_rate": metrics.get("pass_rate"),
                    "selection": _selection_identity(metrics, {}),
                }
            )

    runs = _scan_records(runs_dir)
    healthy_runs = [r for r in runs if "error" not in r]

    # link: a run is comparable evidence for a baseline when benchmark AND
    # case-selection identity match — the gate's own comparability rules.
    links: list[dict[str, Any]] = []
    linked_run_ids: set[str] = set()
    for b in baselines:
        if "error" in b:
            continue
        comparable = [
            r["run_id"]
            for r in healthy_runs
            if r["benchmark"] == b["benchmark"] and r["selection"] == b["selection"]
        ]
        linked_run_ids.update(comparable)
        links.append(
            {
                "baseline": b["name"],
                "benchmark": b["benchmark"],
                "baseline_run_id": b["run_id"],
                "author": b["author"],
                "comparable_run_ids": comparable,
            }
        )
    orphans = [r["run_id"] for r in healthy_runs if r["run_id"] not in linked_run_ids]

    return {
        "runs_dir": os.path.normpath(runs_dir).replace("\\", "/"),
        "baselines_dir": os.path.normpath(baselines_dir).replace("\\", "/"),
        "baselines": baselines,
        "runs": runs,
        "links": links,
        "orphan_run_ids": orphans,
    }
