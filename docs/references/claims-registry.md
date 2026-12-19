# Claims registry reference

`agent-eval claims` recomputes every number below live from the tree on every
push (CI-blocking). Expected values are pinned constants ON PURPOSE — when a
count legitimately changes, the registry and the docs must move in the same
commit. 17 claims:

| Id | Claim |
|---|---|
| golden_cases | 320 golden cases: 5 patterns x 56 + 40 stateful ticketing |
| benchmarks | 8 benchmarks registered |
| evaluators | 21 evaluators registered |
| tests | 268 tests collected in the full suite |
| incidents | 12 incidents documented with what changed |
| decisions | 20 decision records (alternative, reason, cost) |
| baseline | main baseline carries run_id + author attribution + metrics |
| hand_labels | 56 hand labels behind the judge calibration claim |
| pyproject | single runtime dependency (PyYAML>=6.0.4); Python >=3.11 |
| packaging_metadata | packaging metadata is installable: SPDX license expression with no superseded License:: classifiers (PEP 639, INC-12); [project.urls] present |
| gates_fail_closed | gates fail closed: pass_on_insufficient=false, min 10 cases |
| ci_wiring | CI wires quality + raw-tree + docker-smoke jobs and a blocking eval gate |
| crlf_defense | dataset integrity is CRLF-proof (.gitattributes + byte normalization) |
| docker_modes | two deployment modes via compose (executor runner + read-only dashboard) |
| interview_kit | the interview kit exists with substance (narrative, positioning, evidence map, STAR stories, question bank, deep-dive) |
| engagement_record | the FDE engagement record is complete (brief → discovery → spec → bar → synthesis → write-up) |
| doc_links | every relative file link in README/QUICKSTART + career + fde docs resolves |

Run it: `agent-eval claims` (human table, exit 1 on drift) or
`agent-eval claims --json` (machine). `--fast` skips the pytest-collection
claim. The registry lives in `src/agent_eval_harness/reporting/claims.py`.
