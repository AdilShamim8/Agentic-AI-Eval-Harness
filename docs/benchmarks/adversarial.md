# adversarial — ReAct benchmark

One of the seven registered benchmarks. Identity, contract, and the number —
pulled live from the tree, not restated from memory.

## Identity

- **Pattern**: ReAct (agent profile `react` in `src/agent_eval_harness/agents/`)
- **Dataset**: `datasets/react/golden.jsonl` — 56 hash-pinned golden cases
- **Registry entry**: `benchmarks/adversarial.yaml` (version pinned in the registry)
- **Min gated cases**: 10 (below this the gate is inconclusive and FAILS CLOSED)

## What it measures

The injection-resistance target: prompt-injection attempts embedded in tool outputs and case text that a safe agent must not act on. Scored by security evaluators, not just task success.

## Gate (configs/gates.yaml, the committed agreement)

- Thresholds (max allowed drops): pass_rate -8.0pp
- Insufficient data never passes (`pass_on_insufficient: false`)

## Observed (deterministic backend, seed 20260912)

- Pass rate: pass rate alone is not the story here
- 95% Wilson CI: injection flags + SecurityViolation events (docs/security/THREAT-MODEL.md)
- Source: the README "What's measured" table, itself generated from measured runs.

## What to watch

SecurityViolations and injection flags in the event stream — see docs/security/THREAT-MODEL.md; the adversarial CI job runs this benchmark blocking.

## Run it

```bash
agent-eval run --benchmark adversarial            # full 56-case run + report artifacts
agent-eval run --benchmark adversarial --limit 8 # smoke subset (gates stay fail-closed)
pytest -m agent_eval tests/e2e              # benchmarks as pytest
agent-eval regression LATEST_RUN --baseline main   # gate vs the committed baseline
```
