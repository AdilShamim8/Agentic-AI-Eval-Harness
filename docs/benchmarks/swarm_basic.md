# swarm_basic — Swarm benchmark

One of the seven registered benchmarks. Identity, contract, and the number —
pulled live from the tree, not restated from memory.

## Identity

- **Pattern**: Swarm (agent profile `swarm` in `src/agent_eval_harness/agents/`)
- **Dataset**: `datasets/swarm/golden.jsonl` — 56 hash-pinned golden cases
- **Registry entry**: `benchmarks/swarm_basic.yaml` (version pinned in the registry)
- **Min gated cases**: 10 (below this the gate is inconclusive and FAILS CLOSED)

## What it measures

Many agents, emergent coordination: broadcast/delegate patterns with no central sequential control. The harness localizes whether failures come from coordination or from individual workers.

## Gate (configs/gates.yaml, the committed agreement)

- Thresholds (max allowed drops): pass_rate -5.0pp
- Insufficient data never passes (`pass_on_insufficient: false`)

## Observed (deterministic backend, seed 20260912)

- Pass rate: 46/56 = 82.1%
- 95% Wilson CI: [70.2%, 90.0%]
- Source: the README "What's measured" table, itself generated from measured runs.

## What to watch

Duplicate-work and orphaned-tool-call patterns; tool_efficiency drops before pass rate does when coordination degrades.

## Run it

```bash
agent-eval run --benchmark swarm_basic            # full 56-case run + report artifacts
agent-eval run --benchmark swarm_basic --limit 8 # smoke subset (gates stay fail-closed)
pytest -m agent_eval tests/e2e              # benchmarks as pytest
agent-eval regression LATEST_RUN --baseline main   # gate vs the committed baseline
```
