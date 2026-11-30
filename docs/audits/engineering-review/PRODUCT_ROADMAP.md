# Product Roadmap

Priorities: C = critical fix (all done in this audit), N = near-term hardening,
M = medium-term engineering, F = optional future. Each item: limitation →
impact → benefit → complexity → security → testing → priority.

## C — Critical fixes (shipped in this audit, commits f20f36e..d09b3a0)

All 16 findings F-01..F-16 (see FINDINGS.md). None remain open.

## N — Near-term hardening (next 1–2 weeks)

1. **Observe CI end-to-end** — the audit replayed every CI command locally,
   but GitHub Actions outcomes were not directly observable from the audit
   environment. First action after merge: watch one full run of ci.yml +
   eval-gate.yml + security.yml on the pushed commits.
   Impact: closes the last verification gap. Complexity: trivial.
   Security: none. Testing: the workflows themselves.
2. ~~**Triage pip-audit advisories to zero, then make it blocking**~~ —
   DONE (2026-11-30): audit ran clean (0 known advisories for the current
   dependency resolution); security.yml step is now blocking.
3. ~~**Docker runtime verification**~~ — DONE (2026-11-30): ci.yml gained a
   docker-smoke job (compose config, image build, executor profile runs,
   read-only viewer serves + refuses POST /api/run with 503 in-container);
   compose file documents the uid-10001 writability requirement.
4. **Live judge measurement campaign** — with a real endpoint, measure
   latency/cost/reliability and publish them as *measured* (replacing
   *Not measured yet*). Complexity: low (contract already tested via
   doubles). Security: egress is operator-configured. Testing: judge
   contract suite already exists.

## M — Medium-term engineering improvements (1–2 months)

1. **Judge egress allowlist** — pin judge hosts explicitly (beyond base_url);
   blocks misconfigured endpoints. Complexity: low. Security: +. Testing: unit.
2. **Baseline governance** — signed baselines (author, benchmark identity,
   selection digest already recorded); a CLI to re-baseline with diff
   evidence. Complexity: medium. Security: + (repudiation). Testing: unit.
3. ~~**Experiment lineage**~~ — DONE (2026-11-30): `agent-eval lineage`
   builds a queryable index from the artifacts on disk: every baseline
   (name, run_id, author, selection identity), every run record, the
   runs↔baseline comparability LINKS (the gate's own rules: benchmark +
   case-selection identity), orphan runs nobody gates against, and corrupt
   files surfaced with errors instead of stopping the scan.
4. **Dashboard authn/authz if exposure beyond loopback is ever required** —
   today documented single-operator; add tokens + rate limits before any
   multi-user exposure. Complexity: medium. Security: ++. Testing: security suite.
5. ~~**Concurrency beyond serialization**~~ — DONE (2026-11-30, phase 1):
   `$AEH_WEB_EXECUTION=process` executes each dashboard run in an
   isolated subprocess (own interpreter + guards) instead of queueing on
   the execute lock — concurrent runs complete in parallel over atomic
   artifacts. The default remains the documented serialized in-process
   mode (the process-global network guard is not concurrency-safe in
   one interpreter); a background job queue with async completion is
   the documented next phase if anyone asks for it (D17).
6. **Statistical extensions** — bootstrap CIs SHIPPED (2026-11-30):
   `bootstrap_delta_ci` (deterministic percentile bootstrap, 10k
   resamples, fixed seed) reported in `compare` next to McNemar as
   uncertainty on the delta; it never overrides gate verdicts (n<30 still
   fails closed). Sequential testing for long runs remains OPEN.
7. ~~**Observability — OTLP exporter**~~ — DONE (2026-11-30): `agent-eval
   otlp RUN_ID [--dry-run] [--endpoint http://localhost:4318/v1/traces]`
   converts a run's recorded events into OTLP/HTTP JSON spans — one trace
   per case, one span per event, sha256-derived deterministic trace/span
   ids, payloads redacted at the same export boundary as JSONL, zero new
   dependencies (stdlib urllib), failures return `{ok: false}` instead of
   raising. Events were span-shaped from day one; no schema change was
   needed, as promised.

## F — Optional future features

1. OS-level agent isolation (gVisor/namespace per run) for multi-tenant
   hosting — the documented real boundary for B3 agents. Complexity: high.
   Security: ++. Testing: isolation suite. Only if multi-tenant use is ever
   claimed (do not market the current deployment as such).
2. Cross-model benchmarking backends (live model adapters behind the same
   protocol) with measured latency/cost — requires item N4 first.
3. Judge calibration pipelines with multiple annotators (majority vote;
   κ per annotator) — the current single-annotator limitation is labeled.
4. Run storage scalability (SQLite index over run records) — only when run
   counts make file scans slow (currently milliseconds).
5. Web UI accessibility pass (WCAG audit) — DONE, first pass (2026-11-30):
   skip-to-content + <main> landmark, scoped table headers + caption,
   aria-live run feedback (replacing the blocking dialog), keyboard-
   activatable run items (role=button + Enter/Space), aria-labels,
   :focus-visible styles; pinned by test_web_index_accessibility_contract.
   A full WCAG 2.2 AA audit with real assistive tech remains open if the
   dashboard is ever exposed beyond loopback.

**Rule applied throughout: foundational reliability first (done), no
speculative frameworks added, every claim either measured or labeled.**
