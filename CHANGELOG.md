# Changelog

## [Unreleased] — Day-2 autonomous mission (2026-12-21)

### Real framework integrations (the headline change)

All three framework adapters moved from **stub-tested** to **real-framework
tested**, with deterministic controlled components (no LLM, no network, no
credentials, no cost — live-provider execution remains opt-in and unmeasured):

- **LangGraph 1.3.5** executes a compiled `StateGraph` through the harness
  (turn-halt contract; tools through our ToolGateway; our loop caps enforce
  tool_limit). Found+fixed a real adapter defect: node-keyed stream events
  `{'model': {'messages': [...]}}` were invisible to `_messages_of` (stubs
  only returned bare state dicts).
- **OpenAI Agents SDK 0.28.0** (import name `agents`) executes a real Agent
  via `Runner.run_sync` with a scripted `Model.get_response` and a
  gateway-bridged `function_tool`. Found+fixed two real bugs: the adapter
  imported `openai_agents` (never the real import name — the SDK could not
  resolve even when installed) and tool-name resolution read fields
  `ToolCallItem` does not expose (every run recorded the class-name fallback
  `toolcallitem`).
- **CrewAI 1.15.54** executes an Agent+Task+Crew (sequential) with a
  deterministic `BaseLLM`; the adapter now actually emits the
  `tool_visibility: partial` honesty metadata its docstring promised, with a
  "do not treat tool_calls as exhaustive" note; `AgentRunOutcome` gains a
  backwards-compatible `metadata` dict.

See `docs/COMPATIBILITY_MATRIX.md` (new) and `docs/audits/DAY2_GAP_REGISTER.md` (new).

### Other fixes verified this mission

- **claims gate**: the dependabot PyYAML floor bump (6.0.4 -> 6.0.5) red-flagged
  three tests — the claim now validates the invariant (one runtime dep,
  PyYAML with a floor) instead of a literal string. 17/17 claims verified.
- **pytest-bridge example**: broken for any pip-installed user (double plugin
  registration aborting collection); now guarded. Example runs green.
- **statistics cross-checked** against independent references (two
  independent Wilson derivations including quadratic roots; exact-McNemar vs
  binomial tail; bootstrap determinism/coverage/fail-closed), and the
  kappa=1.0 calibration honesty contract is pinned by test (single-annotator
  limitation + provenance caveat must remain).
- **CLI**: all 15 documented commands verified by real execution, including
  the fail-closed GATE INCOMPATIBLE refusal on incomparable evidence.
- Tests: 392 (baseline, 3 red) -> **412 collected, 412 passed**.


## 0.3.0 — 2026-12-19 production-readiness upgrade + final audit

The evaluation platform upgrade: independent state-based evaluation,
systematic error analysis, tau-bench reliability metrics, and the
research/audit evidence chain. All numbers below are measured, not claimed.

### Added
- Independent stateful business-task suite (`ticketing_stateful`, 40 cases):
  success is final STORE STATE equality (tau-bench-style) — the answer-string
  blind spot of the 5 pattern suites is now covered by an evidence source
  whose gold is computed by executing ops through the real store tool,
  independent of the reference agent's parser (finding F-001). Includes
  multi-turn session cases (prior-turn state persisted via
  `context.prior_turn`).
- `state_success` evaluator (21 evaluators total): exact final-state
  equality on the case's declared key projection; unrelated store keys
  cannot poison a case.
- Systematic error-analysis module (`agent_eval_harness.analysis`): versioned
  15-dimension failure taxonomy (13 brief dimensions + NIST AI 600-1-aligned
  confabulation and abstention), sanitized trace ingestion, stratified
  representative-failure selection (evaluator/infra shapes first),
  taxonomy-version-gated label store, and promote-to-regression-case that
  emits a REVIEW PATCH, never an automatic dataset write.
- `agent-eval analyze` / `agent-eval promote` CLI commands.
- pass^k reliability metric (tau-bench, arXiv:2406.12045) in the trials
  path: fraction of cases passing EVERY one of the first k trials, plus
  per-case success distribution; missing verdicts count as failures.
- Judge bias probes (MT-Bench family): position/order-reversal, verbosity,
  repeated-judgment consistency, self-preference/format-vs-content,
  confident-wrong vs hedged-correct — five tests against the shipped
  rubric judge.
- Dataset manifest schema v2: per-suite provenance (source, license,
  purpose); the generator now emits v2 natively (one regeneration command
  reproduces the entire tracked dataset state, ticketing included).
- Research evidence chain: `SOURCE_REGISTER.md` (per-source access stamps —
  all four O'Reilly books verified INACCESSIBLE/403 and recorded as such),
  `BOOK_TO_IMPLEMENTATION.md`, `FRAMEWORK_COMPARISON.md`, and the
  `FINDINGS-2026-12.md` audit register with a prioritized backlog.

### Fixed
- Evidence-claims registry desync after the dependabot PyYAML bump (CI run
  241 failure): registry constant + docs row + fixture literals now move
  together (PyYAML>=6.0.4).
- Clean-room-found test-count drift: TESTS_COLLECTED/README synced to the
  actually-collected 392 (the claims-sync discipline enforced again).
- Manifest regeneration downgrade: `generate_datasets.py` now emits the v2
  schema with ticketing + provenance (a regeneration no longer silently
  drops the suite entry).

### Verified (this release's evidence)
- 392 tests pass (`make test`), 17/17 evidence claims verified, all
  benchmarks VALID, remote CI green (ci/eval-gate/security) on the release
  candidate commit.
- Statistics independently cross-validated against scipy references:
  Wilson CI, exact McNemar, Cohen's kappa, pass^k (edge cases included).
- Evaluation-integrity probes: broken agent scores 0%; big regression is
  blocked (GATE FAIL, exit 1); incompatible/insufficient comparisons fail
  closed; evaluator errors stay classified separately from agent failures.
- FDE 16-step acceptance workflow executed end-to-end on a clean
  environment (baseline -> deliberate regression -> blocked gate ->
  analysis -> targeted fix -> gate PASS).
- Clean-room validation: fresh venv + worktree, sdist/wheel build and
  wheel-install + validate OK, Docker multi-stage non-root image.

### Known limitations (unchanged, honestly labeled)
- Live-judge measurements: BLOCKED (no authorized endpoint in this
  environment; never faked). Single-annotator calibration: BLOCKED for
  external humans; workflow in place.
- Real-framework adapter validation (LangGraph/CrewAI/OpenAI SDK): BLOCKED
  offline — stub-tested with the status honestly recorded in adapter
  headers.
- pass^k on the scripted backend matches mean pass rate by contract
  (deterministic model); it becomes informative with live/sampled agents.

## Unreleased — 2026-11-30 roadmap follow-ups

Audit roadmap execution (see `docs/audits/engineering-review/PRODUCT_ROADMAP.md`);
every item ships with tests and lands as its own commit series.

### Added
- Judge egress allowlist (roadmap M1): judge hosts are pinned explicitly
  beyond `base_url`; misconfigured endpoints are blocked. Egress tests are
  self-contained and opt into loopback egress (fixes the CI `tests.unit`
  import incident, INC-11).
- Blocking `pip-audit` (roadmap N2): the security workflow is a hard gate
  (0 known advisories on the current resolution).
- Docker runtime smoke (roadmap N3): a `ci.yml` job validates the compose
  file, builds the production image, exercises BOTH deployment modes, and
  asserts the read-only viewer's 503 execution refusal in-container.
- Raw-tree CI job: the README's "raw tree tests green even without pip
  install" guarantee is now verified on every push (a `PYTHONPATH` export
  keeps subprocess CLI tests passing on a raw tree).
- Baseline governance CLI (roadmap M2, D15): `agent-eval baseline
  list|show|save|diff` with author attribution, immutable run_id binding,
  and compatibility-checked diffs that refuse incomparable comparisons.
- Experiment lineage index (roadmap M3): `agent-eval lineage` — every
  baseline, every run, the runs↔baseline comparability links (the gate's
  own rules), orphan runs nobody gates against, corrupt files surfaced
  with errors instead of stopping the scan.
- Bootstrap CI for pass-rate deltas (roadmap M6): `bootstrap_delta_ci`
  (deterministic percentile method, 10k resamples, fixed seed) reported
  in `compare` beside exact McNemar; never overrides gate verdicts.
- Web dashboard accessibility pass (roadmap F5): skip-to-content +
  `<main>` landmark, scoped table headers + caption, aria-live run
  feedback, keyboard-activatable run items, `:focus-visible` styles —
  pinned by `test_web_index_accessibility_contract`.
- Evidence claims validator (interview-selection stream):
  `agent-eval claims` — 13 machine-verified self-describing numbers
  (golden cases, benchmarks, evaluators, tests, incidents, decision
  records, baseline attribution, hand labels, single dependency,
  fail-closed gates, CI wiring, CRLF defense, compose modes); exits 1 on
  drift; wired as a blocking CI step. Its first run caught a real drift:
  the legacy main baseline had no author (re-attributed via the
  governance CLI) and the docs said "132/218 tests" against a 256-test
  suite.
- OTLP/HTTP JSON exporter (roadmap M7, D16): `agent-eval otlp RUN_ID
  [--dry-run]` — one trace per case, one span per event,
  sha256-derived deterministic ids, redaction at the same export boundary
  as JSONL, stdlib-only transport (the zero-dependency promise holds);
  export failures return `{ok: false}` and never raise.
- Process-isolated dashboard execution (roadmap M5 phase 1, D17):
  `$AEH_WEB_EXECUTION=process` runs each `POST /api/run` in an isolated
  subprocess (own interpreter + guards) instead of queueing on the
  execute lock — concurrent runs complete in parallel over atomic
  artifacts. Default stays the documented serialized in-process mode;
  benchmark validation stays in-process (400s in both modes); timeouts
  map to 504, executor failures to 500.
- Interview kit (`docs/career/`): STAR stories from the incident log, a
  question bank where every answer cites its artifact, and a
  2-minute/5-minute/whiteboard deep-dive walkthrough.
- Documentation series: a benchmark card per benchmark
  (`docs/benchmarks/`), generated-from-source references
  (`docs/references/` — gates, evaluators, events, failure classes,
  exit codes, env vars, make targets, the claims registry), the
  adapter protocol guide (`docs/adapters/`), concepts 15-20
  (baseline governance, lineage, statistics, process isolation,
  OTLP export, interview selection), a runnable pytest-bridge
  example (`examples/`), CONTRIBUTING, PR/issue templates,
  CODEOWNERS, and dependabot (proposals only — no auto-merge).
- Guard tests: README/QUICKSTART docs-behind-code checks, three-way
  test-count sync (README == claims pin == collected), concept-count
  sync, benchmark-card coverage, community-file presence.
- `make claims`, `agent-eval lineage --fail-on-orphans`.
- Fixed: QUICKSTART documented a `run --baseline` flag that never
  existed — now the real governance flow (`baseline save --run`).

### Fixed
- Windows CI: the lineage empty-dirs test asserted native `str(tmp_path)`
  against deliberately POSIX-normalized paths (the repo's
  machine-readable-path convention, as in INC-9/10) — now compares against
  the normalized form; the code was correct, the assertion was
  platform-dependent.
- Packaging (INC-12): a metadata-only commit added a `License ::` classifier
  next to the SPDX license expression, which PEP 639 forbids — `pip install
  -e .` failed in CI (eval-gate, security) while local suites stayed green
  on the previous install. The classifier is removed, and the claims
  registry gained a version-independent packaging-metadata check (SPDX
  license ⟹ zero `License ::` classifiers; `[project.urls]` present) so
  the class is caught in seconds on every push.

### Changed
- Living claims are machine-enforced: README, evidence map, and the
  90-second story numbers now move with the claims registry in the same
  commit (test counts 218/132 → 265; incident counts 8 → 12 as INC-9..12
  landed in the log; 8 of 12 found by the platform's own machinery).

## Unreleased — 2026-10 engineering audit & hardening

End-to-end audit (evidence in `docs/audits/engineering-review/`); every fix
ships with regression tests (218 passing, up from 152 at baseline).

### Fixed — correctness & integrity
- Run identity v2: case selection + model config are part of the preimage;
  distinct experiments no longer silently overwrite each other's records
  (a `--limit 8` run used to replace a full 56-case record).
- Regression gates verify comparability (benchmark / dataset / case
  selection / evaluator set) before trusting any numbers — fail closed
  with `incompatible_*` findings; no more cross-benchmark comparisons.
- `min_cases_for_gate` honored from the level `configs/gates.yaml` declares
  (per-benchmark > default > top-level > 10); boundary semantics tested.
- Live-judge responses validated against an explicit contract (score in
  [0,1], boolean-or-'true'/'false' passed agreeing with score, required
  rationale, numeric confidence); every violation/transport failure falls
  back to the deterministic rubric RECORDED — counted at run level
  (`metrics.judge_fallbacks`), per-case events, and a report section.
  `passed:'false'` (string) no longer false-passes a case.
- Network sandbox boundary v0.2: the block is lifted only for the trusted
  evaluator phase (`guard.allowed()`) — a live judge can actually evaluate
  during a sandboxed run; `socket.socket(fileno=...)` wraps allowed so
  servers keep accepting during runs; SecurityViolation no longer escapes
  LiveJudge.
- Atomic run artifacts: record + events written via tmp + os.replace (no
  partial reads, no clobber on crash); dashboard POST /api/run serialized.
- Dashboard: explicit deployment modes — read-only viewer refuses execution
  with 503 (was an opaque 500 on the read-only compose mount); input
  validation with 4xx (benchmark/skill/limit; limit=0 no longer silently
  means a full run); 1 MiB body cap (413); stored-XSS escaping (esc() +
  data-run-id delegation, no inline onclick); same-origin default (no
  ACAO:*); nosniff.
- CLI works without rich on every error/warning path (was AssertionError
  crashes on the documented minimal install).
- `PermissionPolicy.from_dict` no longer crashes for any `permissions`
  block (feature was unusable); secure defaults never silently dropped.
- `AEH_RUNS_DIR` / `AEH_BASELINES_DIR` (declared by the Dockerfile) are now
  actually read — single source of truth for storage defaults.
- Makefile: recipes used 8 spaces instead of TABs — every `make` invocation
  aborted with 'missing separator'; all documented make workflows were
  broken. `gate` selects the run id explicitly (no `ls -t` mtime guessing).
- CI: ruff lint/format + mypy are BLOCKING (were `|| true` while the repo
  had real failures); eval-gate gates the explicitly captured react_basic
  run (was the newest-mtime artifact, cross-benchmark).
- mypy clean (was 15 errors); ruff format applied (was 42+ files failing).
- Self-review pass (2026-10, post-audit): live-judge response-SHAPE violations
  (content=null, non-dict message/choices) raised AttributeError/TypeError that
  escaped `evaluate()` into the evaluator phase — the exact failure class the
  live-judge contract fix was meant to contain. Now: explicit envelope shape
  validation (`_InvalidLiveResponse` with specific messages → recorded rubric
  fallback) plus `AttributeError`/`TypeError` in the fallback except tuple as
  defense in depth; nothing escapes, every fallback is recorded and counted.

### Removed
- Stale release-layout duplicates: `source/` (67 files, drifted from src/),
  `infra/.github/`, root `MANIFEST.sha256` — unread, regenerable, and
  actively misleading. `evaluators/` reviewer copies refreshed from src/.

## 0.2.1 — 2026-09-16

Production readiness, web dashboard, cross-platform compatibility, and deployment packaging.

### Added
- `agent-eval serve`: Built-in zero-dependency web dashboard server and REST API for visual benchmark run inspection, per-case trajectory replays, and browser-based benchmark execution.
- Production containerization: Multi-stage `Dockerfile`, `docker-compose.yml`, non-root user execution, and `.dockerignore`.
- Cross-platform CI matrix: Added Windows runner (`windows-latest`) alongside Ubuntu in `.github/workflows/ci.yml`.
- Make targets: `make serve`, `make docker-build`, and `make docker-run`.

### Fixed
- Cross-platform encoding: Resolved `UnicodeEncodeError: 'charmap'` and UTF-8 console output issues on Windows.
- Dataset line-ending determinism: Enforced `newline="\n"` on dataset generation for exact SHA-256 byte-matching across all operating systems.
- Pytest collection warnings: Suppressed `PytestCollectionWarning` on `TestCase` schema dataclass.

## 0.2.0 — 2026-09-12

FDE rebuild: the platform re-landed against the FDE field guide's portfolio
contract (six principles, constraint-simulation checklist, presentation
rules). Product behavior unchanged where it was already right; handover,
demo, and engagement-record layers added; two real incidents found and fixed.

### Added
- `make demo` (`scripts/demo.py`): the two-minute one-command demo — healthy
  run → deliberately injected regression (−26.8pp) → GATE FAIL with exit 1 →
  per-case diagnosis (flips, McNemar p = 6.1e-05, 3-bucket taxonomy). Shows
  the failure path on purpose; dated output; works from a clean clone.
- `agent-eval status`: operator weekly health view — latest run per
  benchmark vs baseline (pp drift + verdict), golden-dataset sha256s, judge
  calibration state; exits 1 on regression so cron can watch it. 5 unit
  tests.
- Engagement record (`docs/fde/`): verbatim fictional-composite customer
  brief, discovery notes (questions / assumptions killed / scope cut),
  requirements spec (US-1..7, FR-1..10, NFR-1..8), acceptance criteria +
  outcome metrics frozen in writing before the build with measured results.
- FDE synthesis (`docs/fde/FDE-SYNTHESIS.md`): what the field guide teaches,
  applied — six principles, brief #12 mapping, constraint checklist (6/6),
  presentation contract, repo hygiene (9/9), and the three conscious
  departures from the guide.
- Handover artifacts: RUNBOOK.md (alarm-by-alarm ops procedures, sharp
  edges, escalation — executed by the clean-room validator), INCIDENTS.md
  (8 real incidents incl. 2 found during this rebuild), DECISIONS.md (10
  decision records: alternative / reason / accepted cost).
- Portfolio presentation: docs/fde/WRITE-UP.md (the guide's 8-section
  structure), docs/fde/90-SECOND-STORY.md (+ follow-up depth Q&A).
- README rewritten for the "what is this" first-screen test (one paragraph,
  one sketch, one demo command) with handover links.

### Fixed
- INC-7: pytest `eval_case` fixture missing on clean-clone runs — the
  plugin was only registered via the `pytest11` entry point (requires
  install). `tests/conftest.py` now declares `pytest_plugins` explicitly;
  the raw tree tests green without `pip install`.
- INC-8: demo run discovery assumed a new file per run; deterministic run
  ids overwrite instead. mtime-snapshot discovery; documented as runbook
  sharp edge #4.

### Changed
- Version 0.1.0 → 0.2.0; test count 121 → 126; Makefile gains `demo` and
  `status` targets.

## 0.1.0 — 2026-09-12

Initial release: "pytest for Agentic AI".

### Added
- Agent adapter protocol + 5 built-in pattern agents (ReAct, Plan-and-Execute,
  Supervisor, Swarm, Map-Reduce) on a deterministic scripted backend with
  skill/fault knobs; LangGraph / OpenAI Agents SDK / CrewAI adapters
  (import-guarded, stub-tested; real-framework runs: not measured yet).
- Harness: tool gateway with permissions, arg guards, ablatable
  retry/verification/tool-validation/context-optimization; step/tool/time/
  output caps; network sandbox; fault injection.
- 280 machine-verified golden cases (5 patterns × 56; 6 categories incl.
  adversarial and failure-inducing), byte-identical regeneration.
- 20 evaluators: deterministic outcome/tool checks, trajectory + behavioral
  metrics (alignment, efficiency, loop, termination, recovery, planning), and
  LLM-as-judge (deterministic rubric backend measured at Cohen's κ = 1.0 on a
  56-case hand-labeled sample after v1.1 fix; live OpenAI-compatible backend
  implemented, unmeasured).
- Metrics with Wilson 95% intervals; run records + redacted JSONL event logs
  with full version bundles.
- Baselines, comparison (exact McNemar), regression engine with
  benchmark-specific gates and CI exit codes.
- CLI (`agent-eval`): run / list / validate / compare / report / regression /
  baseline / ablate / calibrate / repro / info. pytest plugin + markers.
- CI: ci.yml (lint/type/tests/validation), eval-gate.yml (blocking quality
  gates), security.yml (secret scan, gitleaks, pip-audit, injection eval).
- Experiments executed and recorded: full-suite scores, harness ablation
  attribution, judge calibration (κ 0.082 → 1.0 documented), reproducibility
  (0.0pp same-seed spread), regression demo (gate FAIL on −14.3pp).

### Fixed during the build (see engineering journal)
- Benchmark-config override silently disabling CLI ablation experiments.
- Process-salted `hash()` seeding breaking dataset determinism.
- Double-wrapped answer specs masking gold references from answer evaluators.
- Rubric judge token-F1 verbosity penalty (24/56 false negatives vs humans).
- Agent retry loop re-queueing failed wrong-tool decisions instead of
  re-planning the original action.
