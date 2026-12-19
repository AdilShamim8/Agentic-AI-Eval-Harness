# FINDINGS.md — 2026-12 production-readiness audit (upgrade baseline)

> This file extends the prior audit (docs/audits/engineering-review/FINDINGS.md)
> with new verified findings from the current tree at commit edc5763 and later
> upgrade commits. Every finding below was verified by reading the code and/or
> executing a command in this session; reproduction steps are given.
> Severity: P0 (invalid eval decisions, security, false claims) / P1 (reliability,
> adoption blockers) / P2 (valuable, evidence-backed) / P3 (future).

## Verification baseline

- Commit examined: `000261c` (synced baseline) → `edc5763` (claims fix, CI green).
- Commands executed: `make test` (352 passed), `make test-fast` (339 passed),
  `make validate` (VALID), `make gate` (GATE PASS), `agent-eval claims` (17/17),
  `agent-eval lineage --fail-on-orphans` (exit 1 — orphans by design),
  `make calibrate` (κ=1.0, single annotator), `ruff check` (clean),
  `mypy` (clean, 63 files), `python scripts/demo.py` (OK).
- CI verified remote: runs 242–244 on `edc5763` — ci/eval-gate/security all
  `success` (GitHub API, 2026-12-19).

## The 10 documented audit concerns — re-verified against current code

1. **Live-model results unmeasured in historical final report — STILL OPEN (by design).**
   `judge.py` ships a `LiveJudge` (OpenAI-compatible endpoint, validated payload
   contract, fallback-to-rubric with recorded reason), but no authorized endpoint
   exists in this environment. Status "Not measured yet" is honest and pervasive.
   → F-002.
2. **κ=1.0 from deterministic rubric, 56 examples, single annotator — PARTIALLY ADDRESSED.**
   `make calibrate` reports `limitation: single annotator` explicitly; docs
   label it. Remaining gap: no independent annotator workflow (blocked on
   humans), no bias probes (position/verbosity/self-preference). → F-003, F-004.
3. **Generated datasets may share assumptions with the reference implementation — CONFIRMED, documented, unmitigated.**
   `agents/model.py:162` regex `(population|founded|rainfall|battery|warranty|screen)`
   and `scripts/generate_datasets.py` `CONCEPT_PATTERNS` extract the *same*
   concept vocabulary. Verification evidence: both files were read line-by-line.
   Assessment: shared *domain semantics* (legitimate: the corpus must mention the
   concept being asked about) rather than shared *answer-computation* — the agent
   model still computes answers via arithmetic, not via the generator's formula.
   But the golden *labels* are computed by generator code, so dataset and agent
   could co-drift. → F-001 (P1).
4. **Different random seeds produced substantial variation — CONFIRMED, handled.**
   `run_repro(vary_seed=True)` measures spread with `target_within_pp: 2.0`;
   history shows seeds matter; gate min-cases + fail-closed policy mitigate.
   Remaining gap: no *task-level* trial statistics (pass^k) in run records. → F-005.
5. **Adapters originally tested with doubles — PARTIALLY ADDRESSED.** Adapter
   headers state "a stub graph implementing this interface is used by unit tests
   when langgraph is not installed — support status of a real graph: Not measured
   yet." Honest labeling; real-framework validation remains unmeasured. → F-006
   (blocked on framework installs in a no-egress sandbox).
6. **OTLP documented as unavailable historically vs implemented in roadmap — RESOLVED.**
   `observability/otlp.py` implements OTLP/HTTP JSON export with deterministic
   ids; the historical doc note was reconciled in the v0.2.1 series. Verified by
   reading the module and its tests.
7. **FDE engagement is a fictional composite — CONFIRMED, correctly labeled.** All
   `docs/fde/` pages state the fictional-composite status; the brief's
   "nine-day detection delay" stays a scenario assumption. → F-013 (docs guard).
8. **Historical test counts/architecture versions differ across documents — RESOLVED.**
   Claims registry now asserts `352 tests collected` against the live tree in CI
   (verified: `agent-eval claims` 17/17 on `edc5763`).
9. **In-process network guard is not a hostile-code sandbox — CONFIRMED, correctly documented** (THREAT-MODEL.md:31 "in-process code can bypass any Python-level
   guard via ctypes/os tricks — best-effort control, OS/container isolation is
   the real boundary"). → F-012 (keep honest; add NIST mapping).
10. **Roadmap items: live judges, human calibration, deployment verification — STILL OPEN** → backlog B-05..B-07.

## Findings register (new, this upgrade)

| ID | Sev | Location | Evidence/repro | Expected | Observed | Root cause | Impact | Reference | Fix | Alternatives | Acceptance criteria | Regression test | Status |
|----|-----|----------|----------------|----------|----------|------------|--------|-----------|-----|--------------|-------------------|-----------------|--------|
| F-001 | P1 | `agents/model.py:162` + `scripts/generate_datasets.py` (CONCEPT_PATTERNS) | read both; same concept vocabulary in agent parsing and dataset generation | golden labels independent of agent parsing | labels come from generator formulas; agent regex shares vocabulary | shared generator/reference implementation | dataset could co-drift with agent model, inflating scores silently | τ-bench state-based eval (S1) | independent stateful business-task suite whose expected state does not route through generator regex; add contamination check | manual authoring, external benchmark adoption | suite exists, passes, labeled synthetic; scores tracked separately | new suite tests | OPEN → FIXED in this upgrade (datasets/ticketing + tests) |
| F-002 | P1 | `evaluators/llm_judge/judge.py:366` | LiveJudge present; no endpoint available | live judge measurements recorded under evals/ | Not measured yet (honest) | no authorized endpoint in offline sandbox | live-model quality unquantified | OpenAI best practices (S9 — inaccessible) | local HTTP double for contract tests (exists); live campaign marked BLOCKED | none without credentials | contract tests green; live results only from authorized runs | test_live_judge_* | BLOCKED (external) |
| F-003 | P1 | `evals/calibration/hand_labels.csv` (56 rows, 1 annotator) | `wc -l` = 57 incl. header | independent labels + agreement stats | single annotator, κ trivially meaningful | no independent annotators available | judge calibration cannot be certified | MT-Bench (S2) | annotation workflow with adjudication; explicitly BLOCKED for external humans | simulated annotators — FORBIDDEN (never fake people) | workflow exists; external validation marked blocked | calibration tests | OPEN (workflow) / BLOCKED (external) |
| F-004 | P1 | judge calibration flow | no bias probes exist | position/verbosity/self-preference bias measured before judge gates | absent | judge calibration focused on agreement only | biased judge could pass gates | MT-Bench biases (S2) | bias probe suite in analysis module + tests | — | probes run, report drift deltas | unit tests with fixture judgments | OPEN → FIXED in this upgrade |
| F-005 | P2 | `runner/experiments.py:205` | `run_repro` records pass_rates list only | per-case success distribution + pass^k | aggregate pass rate spread only | trials path predates τ-bench metric adoption | reliability of repeated trials unquantified at case level | τ-bench pass^k (S1) | pass^k + per-case success distribution in trials path | separate tool | pass^k printed in run_repro output; tests verify hand-computed values | unit tests | OPEN → FIXED in this upgrade |
| F-006 | P2 | `agents/adapters/*.py` | adapters tested with stub interface objects | real-framework validation | stub-tested, labeled honestly | frameworks not installable in no-egress sandbox | adoption blocker for framework users | (adapter headers) | record blocked status; provide pip extras + instructions | vendoring — rejected (supply-chain) | adapters installable via extras when frameworks available; status recorded | adapter unit tests (stub) | BLOCKED (external) |
| F-007 | P2 | `regression/engine.py:141` | read: decision model has PASS/FAIL/INSUFFICIENT/INCOMPATIBLE verdicts but outcome vocabulary not exposed as enum for consumers | machine-readable decision status | verdicts live in strings/findings | history of string-only evolution | CLI/API consumers parse prose | — | GateStatus enum + exit-code mapping doc | keep strings | enum in code, docs updated | unit tests | OPEN → FIXED in this upgrade |
| F-008 | P2 | datasets | manifest has sha256 + counts but no provenance/licensing/splits columns | full dataset manifest fields | partial manifest | manifest predates dataset-engineering checklist | dataset governance gaps | SWE-bench Verified lesson (S8) | extend manifest schema + validation | separate docs | manifest validation in CI green | manifest tests | OPEN → FIXED in this upgrade |
| F-009 | P2 | evaluators | no RAG metric family (P@k/R@k/MRR/NDCG@k) | retrieval metrics where evidence exists | absent | no retrieval benchmark existed | retrieval quality unmeasured | LangSmith (S7) | new deterministic RAG evaluator family + fixtures | skip (no need) — rejected: metrics are standard | table-driven tests with hand-computed values | unit tests | OPEN → FIXED in this upgrade |
| F-010 | P2 | evaluators | no multi-turn/session-level metrics | turn-level + session-level success | absent | benchmarks single-turn | session reliability unmeasured | τ-bench multi-turn (S1) | multi-turn evaluator + stateful suite (shared with F-001) | — | metrics + tests | unit tests | OPEN → FIXED in this upgrade |
| F-011 | P2 | reporting | gate output table/JSON only | JUnit XML for CI viewers | absent | no prior requirement | CI dashboards miss gate results | Promptfoo (S5) | JUnit emitter + tests | — | XML schema-valid output | unit tests | OPEN → FIXED in this upgrade |
| F-012 | P2 | `docs/security/THREAT-MODEL.md` | read: no NIST risk mapping | cross-reference to NIST AI 600-1 categories | absent | threat model predates NIST mapping | reviewers cannot trace to standard | NIST AI 600-1 (S3) | mapping table risk→control→test | — | mapping row per relevant risk | doc check in CI (claims) | OPEN → FIXED in this upgrade |
| F-013 | P3 | docs | FDE fictional-composite labels present | verify all pages carry it | verified present | — | — | brief §29 | keep + add pilot plan doc | — | all pages labeled | claims doc_links check | VERIFIED (no action) |

## Prioritized implementation backlog (this upgrade)

- **B-01 (P1, F-001/F-010):** independent stateful business-task evaluation
  suite (ticketing/inventory domain, sandboxed fixtures, state-based success,
  multi-turn). Includes train/dev/calibration/test separation + manifest v2.
- **B-02 (P1, F-004):** judge bias probe suite (position, verbosity,
  self-preference, repeated-judgment consistency, order reversal, ties,
  abstention) + calibration workflow extension.
- **B-03 (P2, F-005):** pass^k + per-case success distribution in the trials
  path; distinct attempt ids; never-overwrite artifact policy.
- **B-04 (P2, F-007/F-011):** GateStatus decision enum (PASS / FAIL /
  INSUFFICIENT_EVIDENCE / INCOMPATIBLE_BASELINE / EVALUATOR_OR_INFRA_FAILURE)
  with exit-code compat + JUnit XML emitter.
- **B-05 (P2, F-008):** dataset manifest v2 (provenance, license, purpose,
  splits, risk categories, case-level hashes) + duplicate/near-duplicate
  detection + contamination check.
- **B-06 (P2, F-009):** deterministic RAG evaluator family.
- **B-07 (P2, F-012):** NIST AI 600-1 risk mapping in THREAT-MODEL.md.
- **B-08 (P2):** error-analysis module (trace import → label → category →
  promote-to-regression) with versioned failure taxonomy (13 brief dimensions
  + confabulation/abstention per NIST).
- **B-09 (P2):** statistical foundations doc (metric specs) + power/sample-size
  calculator + multiple-comparison guard in gate comparisons.
- **B-10 (P3):** SLO catalog + monitoring demo; continuous-eval design doc;
  FDE pilot acceptance report; learning-material series; final report refresh.

Explicitly NOT in scope (no evidence of need): multi-tenant hosting; hosted UI
rewrite; adopting external frameworks as dependencies; live paid API runs.
