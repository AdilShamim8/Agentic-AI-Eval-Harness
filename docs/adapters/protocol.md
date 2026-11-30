# The adapter protocol — how any framework becomes testable

Three teams, three stacks (LangGraph, OpenAI Agents SDK, CrewAI, plain
Python). The harness never imports a framework; frameworks come to it through
one boundary (D-03):

```
task in → AgentAdapter.run(ctx) → action stream + AgentResult out
```

## What an adapter must do

1. Accept the case's task and drive the framework's agent with it.
2. Route every tool call through `ctx.gateway` — permissions, validation,
   limits, retries, and tracing stay active for ANY framework (that is where
   the ablatable harness layers live).
3. Emit decisions (think/plan/tool_call/handoff/final_answer/malformed) to
   the event recorder via `ctx`, so trajectories are captured at the
   boundary, framework-agnostically.
4. Return an `AgentResult` (trajectory + final answer + failure class).

## What an adapter must NOT do

- Import harness internals beyond the protocol types.
- Bypass the gateway ("just this once" is how permission drift starts).
- Swallow framework exceptions — surface them; `classify_exception` maps
   them to the three-bucket taxonomy (D-06).

## The honest limitation

Adapters see behavior at the boundary only — richer framework internals
(LangGraph state transitions) are invisible by design. The OpenAI SDK and
CrewAI adapters are protocol-complete but their live runtimes are
*Not measured yet* in this build (no egress); the deterministic scripted
backend is what all committed numbers come from (D-01).

Worked examples: `src/agent_eval_harness/agents/` (five pattern agents plus
the adapter implementations).
