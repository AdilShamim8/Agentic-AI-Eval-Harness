# BOOK_TO_IMPLEMENTATION.md — required-book topics → what we actually built

> Purpose: the master brief required study of four O'Reilly books. Their
> interiors were paywalled (see SOURCE_REGISTER.md §A). This matrix maps each
> required *topic* to a primary source we could open and to the concrete
> repository implementation, so nothing is claimed as book-derived when it is
> not.

| Required book topic (from the brief) | Open source that grounded it | Repository implementation (file) | Status |
|---|---|---|---|
| Systematic agent error analysis | τ-bench (S1); LangSmith evaluation types (S7) | `src/agent_eval_harness/analysis/` (error-analysis module: trace import → label → category → promote) | IMPLEMENTED (this upgrade) |
| Building trace datasets | LangSmith (S7); SWE-bench (S8) dataset discipline | `observability/events.py` + new `analysis/traces.py` importer | IMPLEMENTED |
| Failure taxonomies | NIST AI 600-1 (S3) risk list; brief's 13 dimensions | `analysis/taxonomy.py` versioned, 13+2 dimensions incl. confabulation/abstention | IMPLEMENTED |
| Rubric design & judge calibration | MT-Bench (S2) bias set | `evaluators/llm_judge/judge.py` + new bias probes + calibration workflow | IMPLEMENTED |
| Estimating performance under imperfect evaluators | MT-Bench agreement stats (S2) | calibration report kappa/precision/recall/CI | VERIFIED (existing) |
| Multi-turn & memory evaluation | τ-bench multi-turn structure (S1) | stateful business-task suite (turn-level + session-level metrics) | IMPLEMENTED |
| Retrieval/generation (RAG) evaluation | LangSmith (S7) types | RAG metric set (P@k, R@k, MRR, NDCG@k) — only where evidence exists | IMPLEMENTED |
| Tool-use / trajectory evaluation | τ-bench pass^k (S1) | `evaluators/trajectory/behavior.py` + pass^k in trials path | IMPLEMENTED |
| Continuous evaluation in CI | Promptfoo CI/CD (S5) | `regression/engine.py` + fail-closed gates in ci/eval-gate workflows | VERIFIED (existing), extended with JUnit output |
| Human review workflows | LangSmith (S7) feedback loop | annotation CSV workflow + reviewer agreement stats | IMPLEMENTED |
| Accuracy/reliability/cost trade-offs | S1/S2/S5 | cost/latency columns in run records; token usage fields | PARTIAL (live cost: Not measured yet) |
| Statistical methods (sampling, CIs, tests, power) | first principles, verified by unit tests | `metrics/aggregation.py` (Wilson CI, exact McNemar, bootstrap) + new power/sample-size calculator | IMPLEMENTED |
| Agent observability / reliability objectives | OTel GenAI (S6); NIST (S3) | `observability/otlp.py` + SLO doc (docs/ops/SLO.md) | IMPLEMENTED |
| Fault injection / controlled autonomy | τ-bench reliability framing (S1) | `harness/controls.py` + tests/failure_injection | VERIFIED (existing) |
| Incident detection & response | Promptfoo scheduled red-team (S5) | INCIDENTS.md + monitoring demo (docs/ops/monitoring-demo) | IMPLEMENTED |

Rules honored:
1. No row claims the book itself as its source — the books were not readable.
2. Every "IMPLEMENTED" cell names a real file or directory that exists in the tree.
3. Anything not implemented is marked PARTIAL/NOT IMPLEMENTED, never hidden.
