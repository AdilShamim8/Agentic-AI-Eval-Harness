# supervisor_basic — Supervisor benchmark

One of the seven registered benchmarks. Identity, contract, and the number —
pulled live from the tree, not restated from memory.

## Identity

- **Pattern**: Supervisor (agent profile `supervisor` in `src/agent_eval_harness/agents/`)
- **Dataset**: `datasets/supervisor/golden.jsonl` — 56 hash-pinned golden cases
- **Registry entry**: `benchmarks/supervisor_basic.yaml` (version pinned in the registry)
- **Min gated cases**: 10 (below this the gate is inconclusive and FAILS CLOSED)

## What it measures

A supervisor routing work among worker agents: handoffs, worker selection, and loop control. Exercises the handoff decision class and multi-agent state handling.

## Gate (configs/gates.yaml, the committed agreement)

- Thresholds (max allowed drops): pass_rate -5.0pp
- Insufficient data never passes (`pass_on_insufficient: false`)

## Observed (deterministic backend, seed 20260912)

- Pass rate: 45/56 = 80.4%
- 95% Wilson CI: [68.2%, 88.7%]
- Source: the README "What's measured" table, itself generated from measured runs.

## What to watch

Loop detection (a supervisor that never terminates) and handoff targeting accuracy; termination_success is the headline metric.

## Run it

```bash
agent-eval run --benchmark supervisor_basic            # full 56-case run + report artifacts
agent-eval run --benchmark supervisor_basic --limit 8 # smoke subset (gates stay fail-closed)
pytest -m agent_eval tests/e2e              # benchmarks as pytest
agent-eval regression LATEST_RUN --baseline main   # gate vs the committed baseline
```
