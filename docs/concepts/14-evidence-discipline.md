# Evidence Discipline

## Why
A platform whose founding rule is "no fabricated results" is one honest
refactor away from a fabricated result: the code gets measured, but the
*docs describing the measurements* rot — "132 tests" survives a hundred
commits after the suite passed it, and the number you say in an interview
is now a claim with no artifact behind it. Evidence discipline means the
project's self-description is subject to the same verification machinery
as the thing it measures.

## How
Every number the project says about itself is either computed from the
tree on demand, or it fails CI. Four pieces, one contract each:

- **Claims registry** (`agent-eval claims`, blocking CI step): 13
  self-descriptions — 280 golden cases, 7 benchmarks, 20 evaluators, test
  count, 11 incidents, 20 decision records, baseline attribution, hand
  labels, single runtime dependency, fail-closed gates, CI wiring, CRLF
  defense, compose modes — recomputed live from bytes/YAML/TOML on every
  push; exit 1 on drift. Expected values are pinned constants ON
  PURPOSE: a check that derives expectations from the tree can never
  fail, and a check that cannot fail is not evidence. When a count
  legitimately changes, the registry and the docs must move in the same
  commit — the failure forces the sync.
- **Evidence map** (`docs/career/evidence-map.md`): claim → artifact →
  command, one row per interview answer, with the validator as the
  enforcement layer.
- **Incident log** (`INCIDENTS.md`): symptom → diagnosis → fix → what
  changed; 7 of 11 found by the platform's own machinery, which is the
  product's argument applied to itself.
- **Decision records** (`DECISIONS.md`): the alternative, the reason,
  the accepted cost — the only section that exhibits judgment.

The first `agent-eval claims` run proved the design point immediately:
it caught an unattributed legacy baseline (re-attributed via the
governance CLI, metrics verified byte-identical) and docs claiming
"132/218 tests" against a 256-test suite.

## Trade-offs
- Exact pinned counts vs low-maintenance floors: "≥ 250 tests" would
  never fail, so it would never verify anything; the exact count makes
  every test-adding commit touch one constant and one doc line — the
  friction IS the feature.
- Counting live vs checking artifacts into CI: every claim is a
  read-only scan plus one `pytest --collect-only`, seconds in CI; no
  benchmark re-runs — behavior verification stays where it belongs
  (the suites), the claims validator verifies *documentation*.
- Markdown docs vs generated docs: the evidence map is hand-written but
  machine-checked; generation would guarantee consistency at the cost of
  the human argument, and the argument is the point.

## Failure modes
- Registry expectations drifting away from docs with the code passing
  both — countered by the same-commit rule and by the docs' numbers
  being quoted from the registry's own output.
- Claims that verify structure but not meaning (a file exists with 56
  rows that are all zeros): countered by semantic checks where cheap
  (per-pattern counts, author non-empty, thresholds parsed and compared)
  and by the measurement suites where not.
- The validator becoming a rubber stamp: each claim carries its claim
  sentence, expected, and actual in the CI table — a reviewer reads the
  deltas, not a green checkmark.
