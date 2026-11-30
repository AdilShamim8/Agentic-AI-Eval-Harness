# map_reduce_basic — Map-Reduce benchmark

One of the seven registered benchmarks. Identity, contract, and the number —
pulled live from the tree, not restated from memory.

## Identity

- **Pattern**: Map-Reduce (agent profile `map_reduce` in `src/agent_eval_harness/agents/`)
- **Dataset**: `datasets/map_reduce/golden.jsonl` — 56 hash-pinned golden cases
- **Registry entry**: `benchmarks/map_reduce_basic.yaml` (version pinned in the registry)
- **Min gated cases**: 10 (below this the gate is inconclusive and FAILS CLOSED)

## What it measures

Fan-out/fan-in: parallelizable sub-tasks reduced into one answer. Exercises the context optimizer's dedup/trim behavior most aggressively.

## Gate (configs/gates.yaml, the committed agreement)

- Thresholds (max allowed drops): pass_rate -4.0pp
- Insufficient data never passes (`pass_on_insufficient: false`)

## Observed (deterministic backend, seed 20260912)

- Pass rate: 43/56 = 76.8%
- 95% Wilson CI: [64.2%, 85.9%]
- Source: the README "What's measured" table, itself generated from measured runs.

## What to watch

Reducer grounding (every output claim traceable to a mapped input) and context-size management; compound-phrase task splits (INC-6) live here.

## Run it

```bash
agent-eval run --benchmark map_reduce_basic            # full 56-case run + report artifacts
agent-eval run --benchmark map_reduce_basic --limit 8 # smoke subset (gates stay fail-closed)
pytest -m agent_eval tests/e2e              # benchmarks as pytest
agent-eval regression LATEST_RUN --baseline main   # gate vs the committed baseline
```
