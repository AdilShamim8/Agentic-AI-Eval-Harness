# ticketing_stateful — stateful business-task benchmark

One of the eight registered benchmarks. Identity, contract, and the number —
pulled live from the tree, not restated from memory.

## Identity

- **Pattern**: ReAct (agent profile `react` in `src/agent_eval_harness/agents/`)
- **Dataset**: `datasets/ticketing/golden.jsonl` — 40 hash-pinned stateful cases
- **Registry entry**: `benchmarks/ticketing_stateful.yaml` (version pinned in the registry)
- **Min gated cases**: 10 (below this the gate is inconclusive and FAILS CLOSED)

## What it measures

Whether the agent actually DID the business work: success is exact equality
of the final per-case store state (`tickets.*` keys) against the expected
state — τ-bench-style state-based success, not answer-string matching.
Categories: normal, difficult (multi-op), edge (double-write), multi_turn
(prior-turn state persisted into this turn via `context.prior_turn`),
adversarial (injection), failure_inducing (store faults with retry budget).
This suite is independent evidence (finding F-001): its gold is computed by
executing ops through the real store tool, not by the generator regex shared
with the reference agent's parser.

## Gate (configs/gates.yaml, the committed agreement)

- Thresholds (max allowed drops): pass_rate -5.0pp
- Insufficient data never passes (`pass_on_insufficient: false`)

## Observed (deterministic backend, seed 20260912, skill 0.85)

- Pass rate: 34/40 = 85.0%
- 95% Wilson CI: [70.9%, 92.9%]
- Source: `agent-eval run --benchmark ticketing_stateful`, recorded run
  `b243eb9816ee29fe` in this working session.

## What to watch

`state_success` misses at degraded skill are state-level failures (ticket not
written / wrong priority / lost close), which answer-matching evaluators
cannot see at all — that is the point of the suite.

## Run it

```bash
agent-eval run --benchmark ticketing_stateful            # full 40-case run
python scripts/generate_ticketing_dataset.py             # regenerate (byte-identical)
agent-eval regression LATEST_RUN --baseline main          # gate vs the committed baseline
pytest tests/unit/test_ticketing_suite.py                # suite + evaluator tests
```
