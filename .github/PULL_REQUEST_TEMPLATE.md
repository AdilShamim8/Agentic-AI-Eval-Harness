## What

<!-- one or two sentences: what changed and why -->

## Evidence

<!-- how this was verified before pushing (commands + results) -->

- [ ] `make lint type` clean
- [ ] `make test` green (Windows + Linux locally if possible — CI runs both)
- [ ] `make claims` green — counts synced in THIS commit if tests were added
- [ ] `make security validate` green

## Contracts kept

- [ ] No new runtime dependencies (or a D-record accompanies this PR)
- [ ] Raw-tree guarantee intact (`pip install pytest pyyaml && pytest -q` from a clean clone)
- [ ] Determinism preserved (no wall-clock in scoring, no `hash()` seeding)
- [ ] Machine-readable paths stay POSIX-normalized

## Follow-ups

<!-- incident-worthy? docs to update? roadmap item to mark done? -->
