# Experiment lineage

## Why
"We regressed" is not an operator's question. The real one: "this gate
failed — which evidence is it comparing against, and which runs are even
comparable to that baseline?" Answering that used to mean grepping JSON
files by hand mid-incident.

## How
`agent-eval lineage` (roadmap M3) builds a queryable index from the
artifacts on disk: every baseline (name, benchmark, run_id, author,
selection identity), every run record, and the LINK — which runs are
comparable to which baseline, using the gate's own comparability rules
(same benchmark + same case-selection identity). A run with no comparable
baseline is an ORPHAN: reported loudly, because evidence nobody gates
against is evidence that quietly rots. Corrupt files surface as errors and
never stop the scan — an operator needs the index MORE when files are
broken.

## Trade-offs
- Derived, never persisted: the index is rebuilt per command, so it cannot
  drift from the records it indexes (scan is O(runs + baselines),
  milliseconds at current counts).
- Selection identity, not just counts: legacy baselines without a
  selection digest compare by case count (documented in the link record);
  new baselines carry exact digests.

## Failure modes
- Orphan runs accumulating silently — the CLI prints them; the roadmap
  question is whether orphans should be able to fail CI (added later as
  `--fail-on-orphans`).
- A "comparable" link that shares only the benchmark name — rejected:
  selection identity is part of the link rule by construction.

## Experimental evidence
`tests/unit/test_lineage_index.py` (links, orphans, corrupt files, empty
dirs); CI runs the lineage table path on every push via the unit suite.
