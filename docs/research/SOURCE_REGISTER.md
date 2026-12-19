# SOURCE_REGISTER.md — consulted sources with verification stamps

> Purpose: every external source consulted for the production-readiness upgrade,
> with what exactly was accessible, when, and how it maps to repository work.
> Rule: a source appears here only if we actually opened it. Inaccessible
> content is marked INACCESSIBLE and never used as evidence.

## A. Required books (O'Reilly)

| # | Source | Access status | What was actually consulted | How it feeds the work |
|---|--------|--------------|------------------------------|----------------------|
| B1 | *Evals for AI Engineers* — Shreya Shankar, Hamel Husain. https://www.oreilly.com/library/view/evals-for-ai/9798341660717/ | INACCESSIBLE (HTTP 403 — subscription paywall) | Catalog record only (title, authors, ISBN). No chapters were read. | Highest-priority topic areas from the master brief (error analysis, trace datasets, failure taxonomies, rubric design, judge calibration) are covered via the primary technical references below instead. No claim of "book-derived" content is made anywhere in this repo. |
| B2 | *AI Engineering* — Chip Huyen. https://learning.oreilly.com/library/view/ai-engineering/9781098166298/ | INACCESSIBLE (HTTP 403 — redirects to paywall) | Catalog record only. | Chapter 3–4 topics (objective vs subjective evaluation, AI graders, metrics) are covered via LangSmith/OpenAI/MT-Bench primary sources. |
| B3 | *Practical Statistics for Data Scientists* — https://www.oreilly.com/library/view/practical-statistics-for/9781492072935/ | INACCESSIBLE (HTTP 403) | Catalog record only. | Statistical methods (sampling, CIs, hypothesis tests, power) are implemented from first principles with in-repo verification tests, not from the book. |
| B4 | *Agentic Reliability Engineering* — David Jambor. https://www.oreilly.com/library/view/agentic-reliability-engineering/0642572294809/ | PARTIALLY ACCESSIBLE — public catalog confirms the book exists with chapter URLs (ch04, ch15 resolve in search results); full text is 403-paywalled. Author's publication announcements (LinkedIn) confirm publication. | Catalog + search snippets only. | Reliability topics (observability, fault injection, SLOs) are grounded in the OTel GenAI conventions and NIST profile below instead. |

**Honest statement:** none of the four books' interiors were readable in this
environment. We did not fabricate chapter content. All book-topic coverage in
this repository comes from openly accessible primary sources (papers, official
frameworks, NIST), which we did open and verify. This register exists so a
reviewer can distinguish the two.

## B. Primary technical references (opened and verified)

| # | Source | URL | Date consulted | Version/date evidence | Sections consulted | Relevant principle | Existing repo implementation | Remaining gap | Proposed original implementation | Validation method | Limitations |
|---|--------|-----|----------------|----------------------|--------------------|--------------------|-------------------------------|------------------------------|------|-----------|------------|-------------|
| S1 | τ-bench paper | https://arxiv.org/abs/2406.12045 | 2026-12-19 | arXiv 2406.12045, submitted 2024-06-17 | Abstract & summary | Reliability metric **pass^k** — an agent succeeds only if it succeeds *consistently* across k repeated trials; final-state evaluation (DB state) rather than string matching | `runner/experiments.py` repeated trials + `regression/engine.py` | No pass^k computation over repeated trials; no state-based business-task benchmark | Add `pass^k` + per-case success distribution to the trials path; add a stateful business-task suite with sandboxed fixtures | Table-driven unit tests with hand-computed pass^k values; e2e demo | τ-bench itself is a retail-domain benchmark; we implement the *metric*, not the dataset (licensing/interfaces differ) |
| S2 | MT-Bench / LLM-as-a-judge | https://arxiv.org/abs/2306.05685 | 2026-12-19 | arXiv 2306.05685, NeurIPS 2023, v4 2023-12-24 | Abstract & summary | Judge biases: position, verbosity, self-enhancement; >80% human agreement for strong judges; mitigation strategies required | `evaluators/llm_judge/judge.py` + calibration flow | No bias tests (position/verbosity/self-preference) for our judge; no pairwise judging | Add judge-bias probe suite (order reversal, tie/abstain handling) to the calibration workflow | Unit tests with fixture judgments; calibration CLI runs | Our live judge is opt-in/offline by default; bias probes run against the deterministic rubric judge |
| S3 | NIST AI 600-1 (GAI Profile) | https://nvlpubs.nist.gov/nistpubs/AI/NIST.AI.600-1.pdf | 2026-12-19 | July 2024, 64 pages (PDF opened and text-extracted) | §1 intro; risk list (CBRN…Confabulation, Data Privacy, Harmful Bias, Information Integrity/Security…) | Risk taxonomy for GAI incl. **Confabulation** (confident false content) and **Data Privacy** (PII leakage) as first-class risks | `security/redaction.py`, `security/injection.py` | Threat model does not yet map to NIST risk categories; no confabulation-focused evaluator dimension | Extend THREAT-MODEL.md with NIST 600-1 mapping; add confabulation/abstention dimensions to the failure taxonomy | Doc cross-check test (risk → control → test) | Voluntary framework, not regulation; we apply only eval-relevant categories |
| S4 | Inspect AI (AISI) | https://inspect.aisi.org.uk/ | 2026-12-19 | Site live; initial release 2024-05 (per citation) | Overview page | Composable eval blocks (dataset/solver/scorer), sandboxing for untrusted model code, 200+ prebuilt evals, web-based viewer | Whole-harness architecture; `web/server.py` dashboard | No docker-sandbox for untrusted agent code (out of scope for our offline contract) — recorded as explicit non-goal | Comparison doc only — see FRAMEWORK_COMPARISON.md | n/a | We stay stdlib-first/offline; Inspect requires its own runtime |
| S5 | Promptfoo CI/CD guide | https://www.promptfoo.dev/docs/integrations/ci-cd/ | 2026-12-19 | Docs page (current) | Full page | `--fail-on-error` gates, exit codes on threshold breaches, JUnit/JSON outputs, secret hygiene in CI, scheduled red-team scans | `regression/engine.py` fail-closed gate + `ci.yml` | Our gate output is JSON/table only — no JUnit XML for CI viewers | Optional JUnit XML emitter for the regression gate | Unit test on emitted XML structure | Promptfoo is Node-based; we do not adopt its runtime |
| S6 | OpenTelemetry GenAI semantic conventions | https://github.com/open-telemetry/semantic-conventions-genai | 2026-12-19 | Repo live; schema URLs still `-dev` status | README/structure | GenAI span/metric/event conventions incl. MCP; still pre-stable | `observability/otlp.py` exporter | Conventions still `-dev`; we document the pinned snapshot we align to rather than a released semver | Pin + document the convention snapshot in docs/adapters/otlp.md | Exporter unit tests assert attribute names | Standard not finalized — attributes may change; we version-gate |
| S7 | LangSmith evaluation types | https://docs.langchain.com/langsmith/evaluation-types | 2026-12-19 | Docs page (current) | Full page | Offline vs online evaluation; regression tests; pairwise evaluation; LLM-as-judge; composite evaluators; production-feedback loop | `runner`, `regression` | No pairwise (A/B) evaluation mode; no production feedback loop doc | Pairwise judge probe (S2) + continuous-eval design doc with trace ingestion | Unit tests | We implement concepts, not LangSmith integration |
| S8 | SWE-bench | https://github.com/SWE-bench/SWE-bench | 2026-12-19 | Repo live (ICLR 2024 oral) | README | Task = issue + repo, eval = executed checks in containers; "Verified" subset exists because some tasks were unsolvable — dataset quality discipline | Dataset manifest/hashes | No independent external dataset suite yet | τ-bench-style stateful suite (S1) covers the "independent evidence" need | New suite tests | SWE-bench is too heavy/resource-intense for our offline single-dependency contract — not adopted |
| S9 | OpenAI evaluation best practices | https://developers.openai.com/api/docs/guides/evaluation-best-practices | 2026-12-19 | INACCESSIBLE (HTTP 403) | — | — | — | — | Dropped: no content opened, no claims made from it | — | — |
| S10 | OpenAI agent evals guide | https://developers.openai.com/api/docs/guides/agent-evals | 2026-12-19 | INACCESSIBLE (HTTP 403) | — | — | — | — | Dropped: no content opened | — | — |

## C. In-repository sources

- `AGENTS.md` — contribution contract (verified 2026-12-19, commit edc5763).
- `docs/audits/engineering-review/*` — prior audit record (verified; see the gap analysis for which concerns remain open).
- `docs/engineering-journal.md`, `DECISIONS.md`, `INCIDENTS.md` — history record used for baseline reconciliation.

## D. Register rules

1. A source with INACCESSIBLE status can never back a factual claim in this repo.
2. Every "principle" column entry must be checkable against the opened URL.
3. Dates of consultation are recorded so future drift of live docs is detectable.
