# Process isolation

## Why
The dashboard executes benchmarks on request. A single interpreter has one
process-global network guard and one GIL-bound benchmark loop — so the
original design serialized every run behind one lock, and "multi-user
dashboard" was out of scope by honesty, not by accident.

## How
Two explicit execution modes (roadmap M5, D17), chosen by
`$AEH_WEB_EXECUTION`:

- **in-process (default)**: serialized under the execute lock. The
  documented single-operator tool. The lock is not a hack — it is the
  guard model stated as a queue.
- **process**: each `POST /api/run` runs in its own subprocess
  (`python -m agent_eval_harness.cli.app run ... --json`) — own
  interpreter, own memory, own guards. Atomic artifacts (tmp +
  os.replace) and unique run ids make parallel runs safe; the lock is
  simply not taken.

Validation stays in-process in BOTH modes (unknown benchmark = 400, never
a subprocess side effect); subprocess timeout maps to 504, executor
failure to 500.

## Trade-offs
- One interpreter spawn per run (~100ms class) vs a warm worker pool —
  a pool must reuse processes, which reintroduces shared state and guard
  lifecycle questions the subprocess-per-run model does not have.
- Synchronous requests still wait for the run (no job queue in this
  phase); what changed is that two clients no longer wait *for each
  other*.

## Failure modes
- Two identical concurrent requests → same deterministic run_id →
  atomic last-writer-wins (no partial reads — the artifact write is
  tmp+replace).
- The child needing `PYTHONPATH` help on a raw tree — handled at spawn
  (INC-11's lesson applied forward).

## Experimental evidence
`tests/unit/test_web_server.py`: response-shape parity, two concurrent
runs completing in parallel with distinct run ids, 400-before-subprocess,
timeout → 504. The serialized-default test is unchanged and still green.
