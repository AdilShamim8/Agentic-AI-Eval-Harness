"""Baseline governance (roadmap M2) — list, inspect, and diff baselines.

Baselines are the reference evidence every regression gate compares against,
yet the only operations available were "save one while running" and "gate
against one". This module gives baselines first-class governance:

- ``list_baselines`` — enumerate every baseline with its identity (benchmark,
  run_id, author, created_at, sample size, pass rate).
- ``diff_baselines`` — structured evidence for re-baselining: overall and
  per-evaluator deltas, plus the same compatibility checks the gate enforces
  (benchmark identity, dataset revision, case selection, evaluator set).
  A re-baseline with a visible diff turns "we moved the goalposts" into
  "here is exactly what moved and by how much, and who approved it".

Attribution model (deliberate, see DECISIONS.md): the immutable binding is
``run_id`` — a hash of the manifest inputs — which ties the stored metrics to
the exact experiment that produced them. ``author`` records the accountable
human who promoted it. Full cryptographic signing was rejected: key
management is out of scope for a single-operator tool and would add ceremony
without adding trust over a content-addressed run id inside a git-protected
branch.
"""

from __future__ import annotations

import os
from typing import Any

from agent_eval_harness.core.paths import default_baselines_dir
from agent_eval_harness.core.schemas import BaselineRecord
from agent_eval_harness.regression.engine import load_baseline


def list_baselines(baselines_dir: str | None = None) -> list[dict[str, Any]]:
    """Every baseline in the directory, as identity-summary dicts.

    Sorted by name for stable output. Corrupt files are surfaced, not
    skipped silently: their entry carries an ``error`` key.
    """
    baselines_dir = baselines_dir or default_baselines_dir()
    out: list[dict[str, Any]] = []
    if not os.path.isdir(baselines_dir):
        return out
    for fname in sorted(os.listdir(baselines_dir)):
        if not fname.endswith(".json"):
            continue
        name = fname[: -len(".json")]
        try:
            b = load_baseline(name, baselines_dir=baselines_dir)
        except (OSError, ValueError) as exc:
            out.append({"name": name, "error": f"unreadable: {exc}"})
            continue
        m = b.metrics or {}
        out.append(
            {
                "name": b.name,
                "benchmark": b.benchmark,
                "run_id": b.run_id,
                "author": b.author or "(unattributed)",
                "created_at": b.created_at,
                "cases": m.get("cases"),
                "pass_rate": m.get("pass_rate"),
                "notes": b.notes,
            }
        )
    return out


def _selection_identity(b: BaselineRecord) -> str:
    sel = (b.metrics or {}).get("case_selection")
    if sel:
        return str(sel)
    n = (b.metrics or {}).get("cases")
    return f"n={n}" if n is not None else "unknown"


def _revision(b: BaselineRecord, component: str) -> str:
    rev = (b.versions or {}).get(component, {}).get("revision")
    return str(rev) if rev else "unknown"


def diff_baselines(
    a: BaselineRecord, b: BaselineRecord, gate_config_path: str | None = None
) -> dict[str, Any]:
    """Structured, evidence-first comparison of two baselines.

    Returns overall + per-evaluator deltas and the compatibility verdict the
    gate itself would apply, so a re-baseline decision is made against the
    same rules a challenger run is judged by. Incompatible comparisons still
    show their deltas but are marked ``comparable=False`` — never present an
    incomparable diff as a quality change.
    """
    compat: list[str] = []
    if a.benchmark and b.benchmark and a.benchmark != b.benchmark:
        compat.append(f"benchmark: '{a.benchmark}' vs '{b.benchmark}'")
    if _revision(a, "dataset") != _revision(b, "dataset"):
        compat.append(f"dataset revision: {_revision(a, 'dataset')} vs {_revision(b, 'dataset')}")
    if _selection_identity(a) != _selection_identity(b):
        compat.append(f"case selection: {_selection_identity(a)} vs {_selection_identity(b)}")
    ev_a = _revision(a, "evaluator")
    ev_b = _revision(b, "evaluator")
    if ev_a != ev_b:
        compat.append(f"evaluator set: [{ev_a}] vs [{ev_b}]")

    ma, mb = a.metrics or {}, b.metrics or {}
    per_eval: list[dict[str, Any]] = []
    for ev in sorted(set(ma.get("per_evaluator", {})) | set(mb.get("per_evaluator", {}))):
        ra = float(ma.get("per_evaluator", {}).get(ev, {}).get("pass_rate", 0.0))
        rb = float(mb.get("per_evaluator", {}).get(ev, {}).get("pass_rate", 0.0))
        per_eval.append(
            {
                "evaluator": ev,
                "a": ra,
                "b": rb,
                "delta": round(rb - ra, 4),
                "only_in": None,
            }
        )
    return {
        "a": {"name": a.name, "run_id": a.run_id, "benchmark": a.benchmark, "author": a.author},
        "b": {"name": b.name, "run_id": b.run_id, "benchmark": b.benchmark, "author": b.author},
        "comparable": not compat,
        "compatibility_problems": compat,
        "overall": {
            "a_pass_rate": ma.get("pass_rate"),
            "b_pass_rate": mb.get("pass_rate"),
            "delta": round(float(mb.get("pass_rate", 0.0)) - float(ma.get("pass_rate", 0.0)), 4)
            if ma.get("pass_rate") is not None and mb.get("pass_rate") is not None
            else None,
            "a_cases": ma.get("cases"),
            "b_cases": mb.get("cases"),
        },
        "per_evaluator": per_eval,
    }
