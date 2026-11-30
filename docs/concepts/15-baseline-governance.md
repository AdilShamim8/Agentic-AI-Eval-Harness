# Baseline governance

## Why
A regression gate compares against "the baseline" — but a baseline nobody
signed is just a number with authority it never earned. Governance means:
who promoted it, from which exact run, and is this comparison even valid?

## How
`agent-eval baseline list | show | save | diff` (roadmap M2, D15). `save`
promotes a run record to a named baseline and records the accountable
author (CLI `--author` or `$AEH_BASELINE_AUTHOR`); the immutable half of
the signature is `run_id` — a hash binding the metrics to the exact
experiment. `diff` compares two baselines but refuses to emit numbers for
incomparable pairs (benchmark, dataset revision, selection, evaluator set —
the gate's own rules, D12). `agent-eval lineage` (M3) then answers the
mid-incident question: "which runs are even comparable to this baseline,
and which evidence is nobody gating against?"

## Trade-offs
- Author is free text, not a signature — it attests accountability inside
  the same trust boundary as the repo itself (D15's accepted cost).
- run_id (hash) vs signed manifests: the hash already pins the exact
  experiment inputs; cryptographic signing adds identity, not integrity,
  at real workflow cost. Deferred until multi-maintainer.

## Failure modes
- An unattributed legacy baseline (exactly what `agent-eval claims` caught
  on its first run: the committed `main` predates M2 and had no author —
  re-promoted via the CLI, metrics verified byte-identical).
- Drifting the gate and the baseline silently together — countered by
  baseline promotion living in reviewed diffs, same as gates.yaml.

## Experimental evidence
`tests/unit/test_baseline_governance.py`, `tests/unit/test_lineage_index.py`;
the committed `evals/baselines/main.json` carries run_id + author; the
re-attribution incident is in `INCIDENTS.md` (claims registry entry
`baseline`).
