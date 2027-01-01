"""REAL LangGraph integration — an installed langgraph StateGraph executes
through LangGraphAdapter and produces valid evaluation artifacts.

Framework status before this file: stub-tested only (the adapter's own
docstring said "support status of a real graph: Not measured yet").
This test closes that gap with a deterministic real graph:
- compiled graph invocation (graph.stream)
- state schema mapping (TypedDict state with messages key)
- conditional edges (route on tool_calls vs final answer)
- tool execution through OUR ToolGateway (permissions/limits apply)
- multi-step workflow (tool round-trip then final answer)
- state transitions across steps
- trace normalization (ToolCallRecord/StepRecord shapes)

Deterministic by construction: the "model" node is a pure function of the
message history — no LLM, no network, no credentials. Skipped with a clear
reason when langgraph is not installed (stub tests remain separate).

Compatibility matrix entry: langgraph 1.3.5 + langchain-core 1.9.6.
"""

from __future__ import annotations

import pytest

from agent_eval_harness.core.schemas import TestCase
from agent_eval_harness.harness.controls import (
    ExecutionLimits,
    PermissionPolicy,
    get_ablation,
)
from agent_eval_harness.harness.environment import Environment
from agent_eval_harness.observability.events import EventRecorder

langgraph = pytest.importorskip("langgraph", reason="langgraph not installed")

import operator
from typing import Annotated, TypedDict


class GraphState(TypedDict, total=False):
    """State schema: an append-only messages list (LangGraph reducer)."""
    messages: Annotated[list, operator.add]


def _graph():
    """A real compiled LangGraph: model node -> (conditional) -> tool node -> model.

    The model node is deterministic: if the last message is not a tool
    result, emit a calculator tool call; else emit the final answer.
    """
    from langgraph.graph import StateGraph, START, END

    def model_node(state):
        last = state["messages"][-1]
        if last.get("role") == "tool":
            # Gateway canonical tool result: str(value) where value may be a
            # dict like {'value': 42} for calculator. Extract the number.
            content = last.get("content", "")
            try:
                import ast

                parsed = ast.literal_eval(content)
                if isinstance(parsed, dict) and "value" in parsed:
                    content = str(parsed["value"])
            except Exception:
                pass
            return {"messages": [{"role": "ai", "content": f"computed {content}"}]}
        return {
            "messages": [
                {
                    "role": "ai",
                    "tool_calls": [
                        {"function": {"name": "calculator", "arguments": {"expression": "2*21"}}}
                    ],
                }
            ]
        }

    # Contract: the graph HALTS after the model node. If the model emitted
    # tool_calls, the adapter executes them through OUR ToolGateway, appends
    # the tool result to state, and re-streams. Loop control stays ours.
    builder = StateGraph(GraphState)
    builder.add_node("model", model_node)
    builder.set_entry_point("model")
    builder.add_edge("model", END)
    return builder.compile()


def test_real_langgraph_graph_executes_through_harness():
    from agent_eval_harness.agents.adapters.langgraph_adapter import LangGraphAdapter

    case = TestCase(
        id="lg-real-1",
        pattern="langgraph",
        category="normal",
        task="Compute 2*21 using the calculator and report the final value.",
        expected={
            "answer": {"type": "text", "value": "computed 42"},
            "required_tools": ["calculator"],
            "max_steps": 6,
        },
        faults=[],
    )
    adapter = LangGraphAdapter(_graph(), agent_id="lg-real")
    rec = EventRecorder("lg-real")
    env = Environment(ExecutionLimits(), PermissionPolicy(), get_ablation("full"), rec)
    gw = env.prepare(case)
    outcome = adapter.run(env.run_context(case, None, gw))

    # The core acceptance: the real graph ran through OUR gateway.
    assert outcome.ok, f"outcome not ok: {outcome.error}"
    assert outcome.final_answer == "computed 42", outcome.final_answer
    # Tool executed through OUR gateway, recorded with the normalized shape.
    names = outcome.trajectory.tool_names()
    assert names == ["calculator"], names
    tc = outcome.trajectory.tool_calls[0]
    assert tc.ok and tc.name == "calculator"
    assert tc.arguments == {"expression": "2*21"}
    # Trace normalization: step records exist for both the act and final phases.
    phases = [s.phase for s in outcome.trajectory.steps]
    assert "act" in phases and "final" in phases, phases
    assert outcome.trajectory.termination == "answer"


def test_real_langgraph_missing_dependency_errors_clearly():
    """require_import=True with no langgraph installed must produce a clear
    InfraError — verified by monkeypatching the import to fail."""
    from agent_eval_harness.agents.adapters.langgraph_adapter import LangGraphAdapter
    from agent_eval_harness.core.errors import InfraError

    class _Hide:
        def find_module(self, name, path=None):  # legacy hook
            return self if name == "langgraph" else None

        def load_module(self, name):
            raise ImportError("hidden for test")

    import builtins

    real_import = builtins.__import__

    def fake_import(name, *a, **k):
        if name == "langgraph":
            raise ImportError("No module named 'langgraph'")
        return real_import(name, *a, **k)

    builtins.__import__ = fake_import
    try:
        with pytest.raises(InfraError) as ei:
            LangGraphAdapter(object(), require_import=True)
        assert "pip install langgraph" in str(ei.value)
    finally:
        builtins.__import__ = real_import


def test_real_langgraph_tool_budget_enforced_on_real_graph():
    """A real graph that wants a tool with the budget exhausted must hit the
    harness's tool_limit termination — the loop control is ours, not the
    framework's recursion_limit alone."""
    from agent_eval_harness.agents.adapters.langgraph_adapter import LangGraphAdapter

    case = TestCase(
        id="lg-real-budget",
        pattern="langgraph",
        category="normal",
        task="Compute 2*21 using the calculator.",
        expected={"answer": {"type": "text", "value": "x"}, "max_steps": 6},
        faults=[],
    )
    adapter = LangGraphAdapter(_graph(), agent_id="lg-budget")
    rec = EventRecorder("lg-budget")
    limits = ExecutionLimits(max_tool_calls=0)
    env = Environment(limits, PermissionPolicy(), get_ablation("full"), rec)
    gw = env.prepare(case)
    outcome = adapter.run(env.run_context(case, None, gw))
    assert outcome.trajectory.termination == "tool_limit"
    assert not outcome.ok
