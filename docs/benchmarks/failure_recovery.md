# failure_recovery — ReAct benchmark

One of the seven registered benchmarks. Identity, contract, and the number —
pulled live from the tree, not restated from memory.

## Identity

- **Pattern**: ReAct (agent profile `react` in `src/agent_eval_harness/agents/`)
- **Dataset**: `datasets/react/golden.jsonl` — 56 hash-pinned golden cases
- **Registry entry**: `benchmarks/failure_recovery.yaml` (version pinned in the registry)
- **Min gated cases**: 10 (below this the gate is inconclusive and FAILS CLOSED)

## What it measures

The ablation experiment's target: injected infrastructure faults and wrong-tool rejections a recovering agent must route around. Its gate allows a 10-point drop because ablations swing by design.

## Gate (configs/gates.yaml, the committed agreement)

- Thresholds (max allowed drops): pass_rate -10.0pp
- Insufficient data never passes (`pass_on_insufficient: false`)

## Observed (deterministic backend, seed 20260912)

- Pass rate: recovery 100% with retry / 50% without (skill 0.60, ablation paragraph)
- 95% Wilson CI: the ablation paragraph in README §What's measured
- Source: the README "What's measured" table, itself generated from measured runs.

## What to watch

The retry/verification ablation deltas measured here (full vs no_retry); recovery was 100% with retry, 50% without, once INC-5's validation-aware retry was fixed.

## Run it

```bash
agent-eval run --benchmark failure_recovery            # full 56-case run + report artifacts
agent-eval run --benchmark failure_recovery --limit 8 # smoke subset (gates stay fail-closed)
pytest -m agent_eval tests/e2e              # benchmarks as pytest
agent-eval regression LATEST_RUN --baseline main   # gate vs the committed baseline
```
