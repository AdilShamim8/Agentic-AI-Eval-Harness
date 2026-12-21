# Framework Compatibility Matrix — verified by real execution (2026-12-21)

Tested environment: CPython 3.12.16 (linux x86_64), the repository's
development venv, `pip install langgraph openai-agents crewai`.

| Framework | Tested version | Import name | Adapter | Real-execution test file | Status before | Status now |
|---|---|---|---|---|---|---|
| LangGraph | 1.3.5 (+langchain-core 1.9.6, langgraph-checkpoint 4.4.1) | `langgraph` | `LangGraphAdapter` | `tests/integration/test_langgraph_real.py` | stub-tested; "real graph: Not measured yet" | **real-framework tested** (compiled StateGraph, TypedDict state, turn-halt contract, gateway-mediated tools, our loop caps) |
| OpenAI Agents SDK | 0.28.0 | `agents` | `OpenAIAgentsAdapter` | `tests/integration/test_openai_agents_real.py` | stub-tested; "real-SDK support: Not measured yet" | **real-framework tested** (Agent + Runner.run_sync + function_tool bridged to our gateway + controlled Model) |
| CrewAI | 1.15.54 | `crewai` | `CrewAIAdapter` | `tests/integration/test_crewai_real.py` | stub-tested; "real-crew support: Not measured yet" | **real-framework tested** (Agent+Task+Crew sequential kickoff + deterministic BaseLLM + tool_visibility honesty metadata) |

## Defects found by real execution (all fixed in this mission)

1. **LangGraph event shape**: real streams emit node-keyed updates
   `{'model': {'messages': [...]}}`; `_messages_of` handled only bare state
   dicts — every real-graph event yielded zero messages. Fixed to accept
   both shapes.
2. **Agents SDK import name**: the adapter imported `openai_agents`; the
   PyPI `openai-agents` package's import name is `agents` — a correctly
   installed SDK still hit `InfraError`. Fixed.
3. **Agents SDK tool-name resolution**: `ToolCallItem` (0.28.0) exposes
   `tool_name`/`raw_item.name`, not `.name`/`.tool_call` — every real run
   recorded the class-name fallback `toolcallitem`. Fixed.
4. **CrewAI LLM subclassing**: subclassing `crewai.LLM(model=...)` routes
   through provider validation that demands an API key even when `call()`
   is fully overridden; the no-credential path is subclassing `BaseLLM`
   directly. Documented in the test.

## Deterministic-backend note

All three integrations are exercised with deterministic controlled
components (a pure-function graph node, a scripted `Model.get_response`,
a `BaseLLM` with fixed replies): no LLM calls, no network, no credentials,
no cost. Live-provider execution remains opt-in and not measured in CI.
