"""Framework adapters: LangGraph, OpenAI Agents SDK, CrewAI.

All are import-guarded and raise InfraError with install hints when the target
framework is absent. Unit tests exercise them with duck-typed stubs; the real
frameworks are additionally exercised by installed-framework integration
tests (tests/integration/test_*_real.py) with deterministic controlled
components — no LLM calls, no credentials, no cost. Tested versions and the
defects real execution surfaced live in docs/COMPATIBILITY_MATRIX.md.
"""

from agent_eval_harness.agents.adapters.crewai_adapter import CrewAIAdapter
from agent_eval_harness.agents.adapters.langgraph_adapter import LangGraphAdapter
from agent_eval_harness.agents.adapters.openai_agents_adapter import OpenAIAgentsAdapter

__all__ = ["LangGraphAdapter", "OpenAIAgentsAdapter", "CrewAIAdapter"]
