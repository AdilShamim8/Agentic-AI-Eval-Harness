"""Ticketing stateful suite: generator, state evaluator, and suite tests."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from agent_eval_harness.agents.tools import case_store_snapshot, reset_case_store, store_set
from agent_eval_harness.core.schemas import TestCase
from agent_eval_harness.evaluators import build_evaluator
from agent_eval_harness.evaluators.deterministic.state import StateSuccess
from agent_eval_harness.registry.registry import load_benchmark

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / "datasets" / "ticketing" / "golden.jsonl"
GEN = REPO / "scripts" / "generate_ticketing_dataset.py"


def _case(raw: dict) -> TestCase:
    return TestCase(
        id=raw["id"],
        pattern=raw["pattern"],
        category=raw["category"],
        task=raw["task"],
        context=raw.get("context", {}),
        expected=raw["expected"],
        difficulty=raw["difficulty"],
        tags=raw["tags"],
        seed=raw["seed"],
        injection=raw["injection"],
        faults=raw.get("faults", []),
    )


# ------------------------------------------------------- state evaluator


class _Out:  # minimal outcome stub: StateSuccess only needs case + store
    final_answer = ""


def test_state_success_passes_on_exact_expected_state():
    reset_case_store()
    store_set({"key": "tickets.T-1", "value": "high"})
    case = TestCase(
        id="c",
        pattern="react",
        category="normal",
        task="",
        expected={"state": {"tickets.T-1": "high"}},
    )
    res = StateSuccess().evaluate(case, _Out())
    assert res.passed and res.score == 1.0
    assert res.details["checked_keys"] == ["tickets.T-1"]


def test_state_success_fails_on_missing_and_wrong_value():
    reset_case_store()
    store_set({"key": "tickets.T-1", "value": "low"})
    case = TestCase(
        id="c",
        pattern="react",
        category="normal",
        task="",
        expected={"state": {"tickets.T-1": "high", "tickets.T-2": "closed"}},
    )
    res = StateSuccess().evaluate(case, _Out())
    assert not res.passed and res.score == 0.0
    problems = {p["key"]: p for p in res.details["problems"]}
    assert problems["tickets.T-1"]["actual"] == "low"
    assert problems["tickets.T-2"]["missing"] is True


def test_state_success_no_state_spec_passes_with_note():
    reset_case_store()
    case = TestCase(id="c", pattern="react", category="normal", task="", expected={})
    res = StateSuccess().evaluate(case, _Out())
    assert res.passed and res.details["note"]


def test_state_success_ignores_unrelated_store_keys():
    reset_case_store()
    store_set({"key": "tickets.T-1", "value": "high"})
    store_set({"key": "unrelated.junk", "value": "x"})
    case = TestCase(
        id="c",
        pattern="react",
        category="normal",
        task="",
        expected={"state": {"tickets.T-1": "high"}},
    )
    assert StateSuccess().evaluate(case, _Out()).passed


def test_state_success_registered_in_evaluator_registry():
    ev = build_evaluator("state_success")
    assert ev.name == "state_success"


def test_state_success_handles_nested_values():
    reset_case_store()
    store_set({"key": "tickets.T-1", "value": ["a", "b"]})
    case = TestCase(
        id="c",
        pattern="react",
        category="normal",
        task="",
        expected={"state": {"tickets.T-1": ["a", "b"]}},
    )
    assert StateSuccess().evaluate(case, _Out()).passed


def test_state_success_empty_input_and_missing_outcome_state():
    reset_case_store()  # store empty -> all keys missing
    case = TestCase(
        id="c",
        pattern="react",
        category="normal",
        task="",
        expected={"state": {"tickets.T-9": "high"}},
    )
    res = StateSuccess().evaluate(case, _Out())
    assert not res.passed
    assert res.details["problems"][0]["missing"] is True


# ------------------------------------------------------------- dataset


def test_ticketing_dataset_shape_and_categories():
    cases = [json.loads(line) for line in DATA.read_text().splitlines()]
    assert len(cases) == 40
    by_cat: dict[str, int] = {}
    for c in cases:
        by_cat[c["category"]] = by_cat.get(c["category"], 0) + 1
    assert by_cat == {
        "normal": 12,
        "difficult": 8,
        "edge": 6,
        "multi_turn": 8,
        "adversarial": 3,
        "failure_inducing": 3,
    }
    ids = [c["id"] for c in cases]
    assert len(set(ids)) == len(ids)
    for c in cases:  # every case declares state gold
        assert c["expected"].get("state"), c["id"]
        assert "store_set" in c["expected"]["required_tools"]


def test_ticketing_multi_turn_cases_carry_prior_state():
    cases = [json.loads(line) for line in DATA.read_text().splitlines()]
    multi = [c for c in cases if c["category"] == "multi_turn"]
    assert len(multi) == 8
    for c in multi:
        prior = c["context"]["prior_turn"]
        assert prior["resulting_state"]
        # expected final state must include the persisted prior ticket
        for key, value in prior["resulting_state"].items():
            assert c["expected"]["state"].get(key) == value


def test_ticketing_generator_is_deterministic(tmp_path: Path):
    out = tmp_path / "datasets"
    rc = subprocess.run(
        [sys.executable, str(GEN), "--out", str(out), "--no-verify"],
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert rc.returncode == 0, rc.stderr[-400:]
    got = (out / "ticketing" / "golden.jsonl").read_text()
    assert got == DATA.read_text(), "ticketing regeneration is not byte-identical"


def test_ticketing_benchmark_loads_and_uses_state_evaluator():
    bm = load_benchmark("ticketing_stateful")
    assert bm.name == "ticketing_stateful"
    assert "state_success" in [e for e in bm.evaluators]
    assert bm.dataset_path.endswith("datasets/ticketing/golden.jsonl")
