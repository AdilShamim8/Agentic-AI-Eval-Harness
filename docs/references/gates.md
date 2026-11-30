# Gates reference — the committed agreement

`configs/gates.yaml` is the contract between the team and the gate: thresholds
are MAXIMUM ALLOWED DROPS (negative numbers), per benchmark, per metric.
Changing it is a re-baseline decision, and it belongs in a reviewed diff.

## Per-benchmark thresholds

| Benchmark | Max allowed drops |
|---|---|
| `react_basic` | `evaluator:task_checks` -5.0pp, `pass_rate` -3.0pp |
| `plan_execute_basic` | `pass_rate` -5.0pp |
| `supervisor_basic` | `pass_rate` -5.0pp |
| `swarm_basic` | `pass_rate` -5.0pp |
| `map_reduce_basic` | `pass_rate` -4.0pp |
| `failure_recovery` | `pass_rate` -10.0pp |
| `adversarial` | `pass_rate` -8.0pp |

## Resolution order and fail-closed semantics

- `min_cases_for_gate`: benchmarks.\<name\> > default > top-level > 10.
- `pass_on_insufficient: False` — an inconclusive
  gate FAILS CI (D-05). A gate that silently passes on small-n opens exactly
  where regressions hide.
- Comparability is verified before numbers: benchmark, dataset revision,
  case-selection identity, evaluator set — incompatible comparisons are
  refused outright (D12), never emitted as deltas.
- Deltas come with uncertainty: exact McNemar p + bootstrap CI (M6).
