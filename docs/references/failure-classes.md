# Failure-class reference — the three-bucket taxonomy (D-06)

Every case verdict carries exactly one failure class. The buckets are
load-bearing for CI: conflating them would let an evaluator bug hide inside
"the agent failed."

| Class | Bucket |
|---|---|
| `NONE` |
| `TEST_FAILURE` |
| `AGENT_ERROR` |
| `TIMEOUT` |
| `STEP_LIMIT` |
| `TOOL_LIMIT` |
| `LOOP_DETECTED` |
| `SECURITY_VIOLATION` |
| `EVALUATOR_ERROR` |
| `INFRASTRUCTURE_FAILURE` |

## The buckets

1. **TEST FAILURE** — the agent actually failed the case (wrong answer,
   missing tool, loop). The gate's target.
2. **EVALUATOR ERROR** — the measurement itself failed (D14: live-judge
   evaluate() can never raise into the evaluator phase; fallbacks recorded).
3. **INFRASTRUCTURE FAILURE** — the harness/tool layer failed (timeout,
   step/tool limits, sandbox violations, infra faults).

`classify_exception` maps raised exception types to these classes at run
time; verdicts and reports render them separately so a red CI says *which*
layer broke.
