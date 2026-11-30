# plan_execute_basic — Plan-and-Execute benchmark

One of the seven registered benchmarks. Identity, contract, and the number —
pulled live from the tree, not restated from memory.

## Identity

- **Pattern**: Plan-and-Execute (agent profile `plan_execute` in `src/agent_eval_harness/agents/`)
- **Dataset**: `datasets/plan_execute/golden.jsonl` — 56 hash-pinned golden cases
- **Registry entry**: `benchmarks/plan_execute_basic.yaml` (version pinned in the registry)
- **Min gated cases**: 10 (below this the gate is inconclusive and FAILS CLOSED)

## What it measures

Plan-then-execute: a planning phase produces a task decomposition the executor follows. Sensitive to plan quality and to context drift between planning and execution.

## Gate (configs/gates.yaml, the committed agreement)

- Thresholds (max allowed drops): pass_rate -5.0pp
- Insufficient data never passes (`pass_on_insufficient: false`)

## Observed (deterministic backend, seed 20260912)

- Pass rate: 41/56 = 73.2%
- 95% Wilson CI: [60.4%, 83.0%]
- Source: the README "What's measured" table, itself generated from measured runs.

## What to watch

Planning coverage and degradation when sub-tasks depend on earlier outputs; more variance than react, which is why its gate allows a 5-point drop.

## Run it

```bash
agent-eval run --benchmark plan_execute_basic            # full 56-case run + report artifacts
agent-eval run --benchmark plan_execute_basic --limit 8 # smoke subset (gates stay fail-closed)
pytest -m agent_eval tests/e2e              # benchmarks as pytest
agent-eval regression LATEST_RUN --baseline main   # gate vs the committed baseline
```
