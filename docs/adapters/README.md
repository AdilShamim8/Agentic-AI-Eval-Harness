# Adapters

- [protocol.md](protocol.md) — the boundary contract (task in → actions +
  result out, gateway-mediated), and its honest limitations.

Implementation: `src/agent_eval_harness/agents/` — five deterministic pattern
agents (the harness's own test subjects) plus the framework adapters.
Live-framework measurements remain *Not measured yet* in this build (D-01);
the adapter protocol and its doubles are what the committed tests pin.
