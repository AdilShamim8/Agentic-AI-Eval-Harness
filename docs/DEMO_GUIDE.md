# DEMO_GUIDE.md — reproducible 3–5 minute demonstration

> Everything below was executed in this audit session; commands are
> copy-pasteable. Expected outputs are abbreviated, not fabricated — run
> them and compare. Total wall-clock: ~1 minute on the offline backend;
> the 3–5 minute budget includes narration.

## Cast

- `agent-eval` CLI (installed via `pip install -e .`)
- `react_basic` benchmark — 56 golden cases
- the offline deterministic backend (no API keys, no network)

## 1. A healthy evaluation (30s)

```bash
agent-eval run --benchmark react_basic
```

Expected: pass rate **50/56 = 89.3%**, 95% Wilson CI **[78.5%, 95.0%]**,
loop rate 0%, termination 100%, an events.jsonl artifact path, and a run id
(this session: `c732250d0ba405a9`).

## 2. Promote the healthy run to a baseline (10s)

```bash
agent-eval baseline save main --run <HEALTHY_RUN_ID> --author you
```

Expected: `baseline 'main' saved` with author attribution.

## 3. An intentionally failing candidate (30s)

```bash
agent-eval run --benchmark react_basic --skill 0.55
agent-eval regression <REGRESSED_RUN_ID> --baseline main ; echo "exit=$?"
```

Expected: **GATE FAIL: REGRESSION DETECTED: 7 metric(s) below threshold** —
overall_pass_rate 0.893→0.554 (delta −0.339 < −0.030) plus 6 more metrics;
`exit=1`. This is the release being blocked.

## 4. Failure localization (30s)

```bash
agent-eval analyze <REGRESSED_RUN_ID>
```

Expected: `25/56 failures`, then representative failures grouped by failure
class — e.g. `react-diff-006 [loop_detected]`, `react-adv-006
[security_violation]` with the failed-evaluator list per case. The 15-
dimension taxonomy version prints at the end (`1.0.0`).

## 5. Targeted correction + reevaluation (30s)

```bash
agent-eval run --benchmark react_basic --skill 0.85
agent-eval regression <FIXED_RUN_ID> --baseline main ; echo "exit=$?"
```

Expected: **GATE PASS: No regressions (overall 0.893 -> 0.893, delta
+0.000)**; `exit=0`. The release is unblocked because the fix — not a
threshold change — restored the metrics.

## Bonus: state-based business evaluation (30s)

```bash
agent-eval run --benchmark ticketing_stateful
```

Expected: **34/40 = 85.0%** — success is whether the ticket store STATE the
agent left behind matches expectations, not answer text.

## Why this demo is honest

- Same commands, same seeds, same outputs every time (deterministic
  backend; the reproducibility contract is tested in CI).
- The regression is injected via the `skill` knob — a genuine agent-quality
  decrease, and the gate catches it with seven failing metrics, exit code 1.
- No screenshots are claimed; terminal transcripts above are the actual
  outputs from this session.
