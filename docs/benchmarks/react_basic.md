# react_basic — ReAct benchmark

One of the seven registered benchmarks. Identity, contract, and the number —
pulled live from the tree, not restated from memory.

## Identity

- **Pattern**: ReAct (agent profile `react` in `src/agent_eval_harness/agents/`)
- **Dataset**: `datasets/react/golden.jsonl` — 56 hash-pinned golden cases
- **Registry entry**: `benchmarks/react_basic.yaml` (version pinned in the registry)
- **Min gated cases**: 10 (below this the gate is inconclusive and FAILS CLOSED)

## What it measures

The canonical single-agent ReAct loop: interleaved think/act/tool decisions under a permissioned gateway. It is the reference pattern every component must handle first (it is also the benchmark the committed `main` baseline gates against in eval-gate CI).

## Gate (configs/gates.yaml, the committed agreement)

- Thresholds (max allowed drops): pass_rate -5.0pp · pass_rate -3.0pp
- Insufficient data never passes (`pass_on_insufficient: false`)

## Observed (deterministic backend, seed 20260912)

- Pass rate: 50/56 = 89.3%
- 95% Wilson CI: [78.5%, 95.0%]
- Source: the README "What's measured" table, itself generated from measured runs.

## What to watch

Tool-selection discipline and step efficiency at the default 0.85 skill; the retry ablation's −12.5pp recovery swing is measured on this family's failure-injection cases.

## Run it

```bash
agent-eval run --benchmark react_basic            # full 56-case run + report artifacts
agent-eval run --benchmark react_basic --limit 8 # smoke subset (gates stay fail-closed)
pytest -m agent_eval tests/e2e              # benchmarks as pytest
agent-eval regression LATEST_RUN --baseline main   # gate vs the committed baseline
```
