# Exit codes reference — what a non-zero CLI means

The CLI documents three exit codes and never invents a fourth:
`0` ok · `1` gate/regression failure · `2` usage/infrastructure error.

| Command | 1 means | 2 means |
|---|---|---|
| `agent-eval run` | (never — a bad run reports failures in the record) | unreadable benchmark/config |
| `agent-eval regression RUN --baseline B` | REGRESSION DETECTED (or gate inconclusive) | run/baseline/gates not found |
| `agent-eval compare A B` | runs not comparable (refuses to emit numbers) | run record(s) not found |
| `agent-eval gate` (make gate) | gate failed | infra error |
| `agent-eval claims` | claim drift: docs vs tree | repo root not found |
| `agent-eval otlp RUN_ID` | export failed (transport/down collector) | events log not found |
| `agent-eval baseline diff A B` | NOT COMPARABLE warning | baseline not found |
| `agent-eval validate` | (never — invalid datasets print issues) | registry unreadable |

CI wiring depends on these semantics: eval-gate gates on `regression`'s exit
code; the claims CI step blocks on exit 1. Any new command must fit the
three-code contract or change it explicitly (with a decision record).
