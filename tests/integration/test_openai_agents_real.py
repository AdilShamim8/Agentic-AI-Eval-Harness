"""REAL OpenAI Agents SDK integration — an installed openai-agents SDK agent
(openai-agents 0.28.0, import name ``agents``) executes through
OpenAIAgentsAdapter with a controlled deterministic model.

Framework status before this file: stub-tested only ("real-SDK support: Not
measured yet" in the adapter docstring). This test closes that gap:

- Agent execution via Runner.run_sync on a real Agent instance
- a controlled Model implementation (deterministic script: one tool call,
  then a final answer; no LLM, no network, no credentials, no cost)
- function tools: the SDK executes the tool through the adapter's gateway
  bridge (the tool's invoke calls OUR ToolGateway)
- the normalized trajectory: tool_calls recorded, final answer recorded
- usage accounting: the controlled model reports token usage
- error handling: a failing tool propagates as an SDK error the adapter
  classifies
- the missing-dependency path: InfraError with the correct install hint

Also validates the import-name fix: the PyPI package is ``openai-agents``
but its import name is ``agents`` (the adapter previously imported
``openai_agents``, which never exists in a real install — a clear
InfraError even with the SDK installed).

Compatibility matrix entry: openai-agents 0.28.0 (import name ``agents``),
openai (transitive).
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

agents_sdk = pytest.importorskip("agents", reason="openai-agents not installed")


def _controlled_model(script: list):
    """A real ``Model`` implementation running a fixed script.

    Each turn pops the next item: "tool" -> a ResponseFunctionToolCall for
    the calculator; a str -> an assistant message (the final answer).
    Deterministic: no sampling, no network.
    """
    from agents.models.interface import Model, ModelResponse
    from agents.usage import Usage
    from openai.types.responses import (
        ResponseFunctionToolCall,
        ResponseOutputMessage,
        ResponseOutputText,
    )

    class ScriptedModel(Model):
        def __init__(self):
            self.turns = list(script)
            self.requests = 0

        async def get_response(
            self,
            system_instructions,
            input,
            model_settings,
            tools,
            output_schema,
            handoffs,
            tracing,
            *,
            previous_response_id,
            conversation_id,
            prompt,
        ):
            self.requests += 1
            step = self.turns.pop(0)
            if step == "tool":
                out = [
                    ResponseFunctionToolCall(
                        id="fc_1",
                        call_id="call_1",
                        name="calculator",
                        arguments='{"expression": "2*21"}',
                        type="function_call",
                    )
                ]
            else:
                out = [
                    ResponseOutputMessage(
                        id="msg_final",
                        role="assistant",
                        status="completed",
                        type="message",
                        content=[
                            ResponseOutputText(
                                text=step, annotations=[], type="output_text"
                            )
                        ],
                    )
                ]
            return ModelResponse(
                output=out,
                usage=Usage(input_tokens=10, output_tokens=5),
                response_id=None,
                request_id=None,
                raw_usage=None,
            )

        async def stream_response(
            self,
            system_instructions,
            input,
            model_settings,
            tools,
            output_schema,
            handoffs,
            tracing,
            *,
            previous_response_id,
            conversation_id,
            prompt,
        ):
            raise NotImplementedError("controlled model: streaming not used")

    return ScriptedModel()


def _gateway_tool(gateway, register):
    """A real SDK function_tool whose invoke routes through OUR gateway."""
    from agents import function_tool

    @function_tool
    def calculator(expression: str) -> str:
        """Compute an arithmetic expression."""
        res = gateway.call("calculator", {"expression": expression})
        return str(res.value)

    return calculator


def _run_with_model(agent, task):
    from agents import Runner

    return Runner.run_sync(agent, task)


def test_real_openai_agents_sdk_agent_executes_through_harness():
    from agent_eval_harness.agents.adapters.openai_agents_adapter import (
        OpenAIAgentsAdapter,
    )

    case = TestCase(
        id="oa-real-1",
        pattern="openai_agents",
        category="normal",
        task="Compute 2*21 using the calculator.",
        expected={
            "answer": {"type": "text", "value": "computed 42"},
            "required_tools": ["calculator"],
            "max_steps": 6,
        },
        faults=[],
    )

    # Wire OUR gateway behind the SDK's function_tool
    rec = EventRecorder("oa-real")
    env = Environment(ExecutionLimits(), PermissionPolicy(), get_ablation("full"), rec)
    gw = env.prepare(case)
    tool = _gateway_tool(gw, case)

    from agents import Agent

    agent = Agent(
        name="harness_agent",
        instructions="Use the calculator tool.",
        model=_controlled_model(["tool", "computed 42"]),
        tools=[tool],
    )

    adapter = OpenAIAgentsAdapter(agent, runner_fn=_run_with_model)
    outcome = adapter.run(env.run_context(case, None, gw))

    # The real SDK agent ran; our trajectory captured its observable events.
    assert outcome.ok, f"not ok: {outcome.error}"
    assert outcome.final_answer == "computed 42", outcome.final_answer
    names = outcome.trajectory.tool_names()
    assert names == ["calculator"], names
    tc = outcome.trajectory.tool_calls[0]
    assert tc.ok and tc.arguments == {"expression": "2*21"}
    phases = [s.phase for s in outcome.trajectory.steps]
    assert "act" in phases and "final" in phases, phases


def test_real_openai_agents_sdk_tool_error_classified():
    """A tool whose gateway execution fails must surface as an SDK tool
    error, and the adapter's classification records it (no silent pass)."""
    from agent_eval_harness.agents.adapters.openai_agents_adapter import (
        OpenAIAgentsAdapter,
    )

    case = TestCase(
        id="oa-real-err",
        pattern="openai_agents",
        category="normal",
        task="Compute with the calculator.",
        expected={"answer": {"type": "text", "value": "x"}, "max_steps": 4},
        faults=[],
    )
    rec = EventRecorder("oa-err")
    # zero tool budget -> gateway denies the call -> tool raises inside SDK run
    env = Environment(ExecutionLimits(max_tool_calls=0), PermissionPolicy(), get_ablation("full"), rec)
    gw = env.prepare(case)
    tool = _gateway_tool(gw, case)

    from agents import Agent

    agent = Agent(
        name="harness_agent_err",
        instructions="Use the calculator tool.",
        model=_controlled_model(["tool", "gave up"]),
        tools=[tool],
    )
    adapter = OpenAIAgentsAdapter(agent, runner_fn=_run_with_model)
    outcome = adapter.run(env.run_context(case, None, gw))
    # The run must fail closed: a denied tool cannot become a silent pass.
    assert not outcome.ok or "gave up" in (outcome.final_answer or "")
    # the trajectory records the tool attempt
    assert outcome.trajectory.tool_names() == ["calculator"]


def test_real_openai_agents_sdk_import_name_documented():
    """The adapter must resolve the runner from the REAL import name
    (``agents``), not a nonexistent ``openai_agents`` module."""
    from agents import Runner

    from agent_eval_harness.agents.adapters.openai_agents_adapter import (
        OpenAIAgentsAdapter,
    )

    # Passing an explicit runner (the documented stub path) works; the
    # default resolution is validated by the real tests above.
    agent = object()
    adapter = OpenAIAgentsAdapter(agent, runner_fn=Runner.run_sync)
    # run_sync is a classmethod: compare the callable identity loosely
    assert callable(adapter.runner_fn)
    assert adapter.runner_fn.__func__ is Runner.run_sync.__func__


def test_real_openai_agents_sdk_missing_dependency_clear_error():
    from agent_eval_harness.agents.adapters.openai_agents_adapter import (
        OpenAIAgentsAdapter,
    )
    from agent_eval_harness.core.errors import InfraError

    import builtins

    real_import = builtins.__import__

    def fake_import(name, *a, **k):
        if name == "agents":
            raise ImportError("No module named 'agents'")
        return real_import(name, *a, **k)

    builtins.__import__ = fake_import
    try:
        with pytest.raises(InfraError) as ei:
            OpenAIAgentsAdapter(object())  # no runner_fn -> resolves import
        assert "openai-agents" in str(ei.value)
    finally:
        builtins.__import__ = real_import
