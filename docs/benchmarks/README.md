# Benchmark cards

One card per registered benchmark — identity, dataset, gate thresholds,
observed numbers (pulled from the README's measured table), and what to
watch. Numbers live in the sources they came from; if a card and the tree
disagree, `agent-eval claims` + the CI tables are the tiebreakers.

| Benchmark | Pattern | Gate (max drops) |
|---|---|---|
| [react_basic](react_basic.md) | ReAct | pass_rate 3.0pp, task_checks 5.0pp |
| [plan_execute_basic](plan_execute_basic.md) | Plan-and-Execute | pass_rate 5.0pp |
| [supervisor_basic](supervisor_basic.md) | Supervisor | pass_rate 5.0pp |
| [swarm_basic](swarm_basic.md) | Swarm | pass_rate 5.0pp |
| [map_reduce_basic](map_reduce_basic.md) | Map-Reduce | pass_rate 4.0pp |
| [failure_recovery](failure_recovery.md) | ReAct + injected faults | pass_rate 10.0pp |
| [adversarial](adversarial.md) | ReAct + injections | pass_rate 8.0pp |

Registry: `agent-eval list benchmarks`. Datasets: `datasets/<pattern>/golden.jsonl`
(56 hash-pinned cases each, byte-identical regeneration verified in CI).
