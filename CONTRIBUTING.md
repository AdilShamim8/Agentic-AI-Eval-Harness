# Contributing

Short version: verify with the same entry point CI uses, move counts in
the same commit as the code that changed them, and record the alternative
you rejected.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .[dev]        # PyYAML is the ONLY runtime dependency
make validate                 # benchmarks + datasets validate
make test                     # full suite
```

## The contracts your change must keep

1. **Zero new runtime dependencies.** If you need one, that's a decision
   record (DECISIONS.md), not a diff.
2. **Raw-tree guarantee**: `pytest -q` passes from a clean clone with only
   pytest + PyYAML installed. If your test imports a sibling via
   `tests.unit`, it will pass locally and fail CI (INC-11) — self-contained
   test files only.
3. **Determinism**: same inputs, byte-identical outputs. Seed everything
   through sha256-derived integers, never `hash()` (INC-2).
4. **POSIX-normalized paths** in machine-readable output; assert against
   the normalized form in tests, not `str(tmp_path)` (INC-9/10, twice).
5. **Counts move with code**: if you add tests, `TESTS_COLLECTED` in
   `src/agent_eval_harness/reporting/claims.py` and the README/evidence-map
   test counts must be updated in the SAME commit — `make claims` tells you
   exactly what drifted (INC-12 is why this is a CI check, not a convention).
6. **Fail-closed**: inconclusive gates fail. Never average away small-n.

## Verification (the CI mirror)

CI runs: ruff check + format, mypy, `agent-eval claims`, the full suite on
Ubuntu AND Windows × Python 3.11/3.12, e2e, benchmark validation, dataset
regeneration, raw-tree (no install), docker smoke, eval gates, security.
Locally: `make lint type test claims security validate`.

## Commit style

One unit per commit, message says what and why (see `git log` — DECISIONS.md
records the alternatives, INCIDENTS.md the failures; new incidents get
entries in the same series). Push one by one: each commit is verified
before the next starts.
