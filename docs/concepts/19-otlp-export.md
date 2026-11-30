# OTLP export

## Why
Events are the system's memory, but memory nobody can replay in their own
tools is a walled garden. The event schema was span-shaped from day one
("name, ts, ids, payload") precisely so this moment would need no schema
surgery.

## How
`agent-eval otlp RUN_ID [--dry-run] [--endpoint http://localhost:4318/v1/traces]`
(roadmap M7, D16):

- **One trace per case** (traceId = sha256(run_id|case_id)), **one span
  per event** — deterministic, derived from event content, never from
  salted state (D-08's rule).
- OTLP/HTTP with **JSON encoding** over stdlib `urllib` — a first-class
  OTLP transport; the zero-dependency promise (D-02) holds.
- Payloads pass the same `redact_payload` boundary as JSONL export —
  secrets never reach a collector that did not already reach the report.
- **Never raises**: a down collector returns `{ok: false, error}`; the
  run's artifacts are untouched (operator tooling, not agent code).

## Trade-offs
- JSON > protobuf in payload size (irrelevant at this event volume);
  no collector-side batch retries — one export attempt, documented.
- Spans are instant events (start == end): the harness records decisions,
  not durations. Durations belong to live latency measurement (roadmap
  N4) and are deliberately not fabricated here.

## Failure modes
- Malformed event logs (non-dict payloads, non-numeric ts) — degrade to
  valid spans, never crash the export (tested; the test caught a real
  `float('not-a-number')` crash on first run).
- A collector that 200s and drops — out of scope; the export result
  reports the HTTP status it got.

## Experimental evidence
`tests/unit/test_otlp.py`: mapping, deterministic ids, redaction,
failure paths, CLI dry-run, a real loopback round-trip, and
malformed-events robustness.
