"""REAL CrewAI integration — an installed CrewAI crew (1.15.54) executes
through CrewAIAdapter and generates evaluation artifacts with an accurate
trace-completeness indicator.

Framework status before this file: stub-tested only ("real-crew support:
Not measured yet"). This closes that gap with a deterministic crew:
- a real Agent + Task + Crew built from the installed package
- crew.kickoff() with a deterministic callback LLM (no network, no keys,
  no cost — CrewAI allows replacing the LLM with any callable)
- sequential process (default): task1 -> task2
- task outcomes recorded as trajectory steps; final output as the answer
- tool usage visibility: CrewAI's crew-level usage tracking is partial for
  externally-managed tools — the adapter flags this honestly
  (tool_visibility metadata), which this test also verifies

Compatibility matrix entry: crewai 1.15.54.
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

crewai = pytest.importorskip("crewai", reason="crewai not installed")


def _deterministic_llm():
    """A BaseLLM implementation with deterministic replies (no network).

    Subclassing crewai.LLM(model=...) routes through provider validation
    which demands an API key even when call() is fully overridden — found
    live 2026-12-21; the supported path is subclassing BaseLLM directly
    (its only abstract method is call()).
    """
    from crewai.llm import BaseLLM

    class DeterministicLLM(BaseLLM):
        def __init__(self):
            super().__init__(model="deterministic-test")

        def call(self, messages, tools=None, callbacks=None, available_functions=None, **kwargs):
            last = messages[-1] if messages else {}
            text = str(last.get("content", last)) if isinstance(last, dict) else str(last)
            if "step one" in text.lower():
                return "STEP1: counted 42 items"
            return "FINAL: the answer is 42"

    return DeterministicLLM()


def test_real_crewai_crew_executes_through_harness():
    from crewai import Agent, Crew, Task

    from agent_eval_harness.agents.adapters.crewai_adapter import CrewAIAdapter

    case = TestCase(
        id="crew-real-1",
        pattern="crewai",
        category="normal",
        task="Count the items and report the final total.",
        expected={
            "answer": {"type": "text", "value": "FINAL: the answer is 42"},
            "max_steps": 6,
        },
        faults=[],
    )

    llm = _deterministic_llm()
    agent = Agent(
        role="counter",
        goal="Count items accurately",
        backstory="A careful counting specialist.",
        llm=llm,
    )
    task1 = Task(
        description="step one: count the items in the inventory.",
        expected_output="the count as text",
        agent=agent,
    )
    task2 = Task(
        description="Report the final total from the count.",
        expected_output="the final total as text",
        agent=agent,
    )
    crew = Crew(agents=[agent], tasks=[task1, task2], process="sequential")

    adapter = CrewAIAdapter(crew, require_import=False)
    rec = EventRecorder("crew-real")
    env = Environment(ExecutionLimits(), PermissionPolicy(), get_ablation("full"), rec)
    gw = env.prepare(case)
    outcome = adapter.run(env.run_context(case, None, gw))

    assert outcome.ok, f"not ok: {outcome.error}"
    assert outcome.final_answer and "42" in str(outcome.final_answer), outcome.final_answer
    # Sequential process: two task steps + a final phase
    phases = [s.phase for s in outcome.trajectory.steps]
    assert phases.count("act") >= 2, phases
    assert "final" in phases, phases


def test_real_crewai_crew_failure_propagates():
    """A crew whose LLM raises must surface as an error outcome (classified),
    never a silent pass."""
    from crewai import Agent, Crew, Task

    from agent_eval_harness.agents.adapters.crewai_adapter import CrewAIAdapter

    from crewai.llm import BaseLLM

    class ExplodingLLM(BaseLLM):
        def __init__(self):
            super().__init__(model="exploding-test")

        def call(self, messages, tools=None, callbacks=None, available_functions=None, **kwargs):
            raise RuntimeError("deterministic failure injection")

    case = TestCase(
        id="crew-real-err",
        pattern="crewai",
        category="normal",
        task="Anything.",
        expected={"answer": {"type": "text", "value": "x"}, "max_steps": 4},
        faults=[],
    )
    agent = Agent(
        role="worker",
        goal="Work",
        backstory="b",
        llm=ExplodingLLM(),
    )
    task = Task(description="do the thing", expected_output="text", agent=agent)
    crew = Crew(agents=[agent], tasks=[task], process="sequential")
    adapter = CrewAIAdapter(crew, require_import=False)
    rec = EventRecorder("crew-err")
    env = Environment(ExecutionLimits(), PermissionPolicy(), get_ablation("full"), rec)
    gw = env.prepare(case)
    outcome = adapter.run(env.run_context(case, None, gw))
    assert not outcome.ok
    assert outcome.error or outcome.failure_class is not None


def test_real_crewai_missing_dependency_clear_error():
    from agent_eval_harness.agents.adapters.crewai_adapter import CrewAIAdapter
    from agent_eval_harness.core.errors import InfraError

    import builtins

    real_import = builtins.__import__

    def fake_import(name, *a, **k):
        if name == "crewai":
            raise ImportError("No module named 'crewai'")
        return real_import(name, *a, **k)

    builtins.__import__ = fake_import
    try:
        with pytest.raises(InfraError) as ei:
            CrewAIAdapter(object(), require_import=True)
        assert "pip install crewai" in str(ei.value)
    finally:
        builtins.__import__ = real_import


def test_real_crewai_trace_completeness_indicator_honest():
    """The adapter must not claim complete tool visibility it cannot have:
    externally-managed crew tools are invisible to kickoff() output —
    the trace-completeness indicator reflects that honestly."""
    from agent_eval_harness.agents.adapters.crewai_adapter import CrewAIAdapter

    assert CrewAIAdapter.TOOL_VISIBILITY == "partial"

    # And the emission side: a successful run must carry the honest metadata.
    from crewai import Agent, Crew, Task

    llm = _deterministic_llm()
    agent = Agent(role="r", goal="g", backstory="b", llm=llm)
    task = Task(description="step one: count", expected_output="text", agent=agent)
    crew = Crew(agents=[agent], tasks=[task], process="sequential")
    adapter = CrewAIAdapter(crew, require_import=False)
    case = TestCase(
        id="crew-visibility",
        pattern="crewai",
        category="normal",
        task="Count the items.",
        expected={"answer": {"type": "text", "value": "x"}, "max_steps": 4},
        faults=[],
    )
    rec = EventRecorder("crew-vis")
    env = Environment(ExecutionLimits(), PermissionPolicy(), get_ablation("full"), rec)
    gw = env.prepare(case)
    outcome = adapter.run(env.run_context(case, None, gw))
    assert outcome.ok
    assert outcome.metadata.get("tool_visibility") == "partial", outcome.metadata
    assert "as exhaustive" in outcome.metadata.get("tool_visibility_note", "")
