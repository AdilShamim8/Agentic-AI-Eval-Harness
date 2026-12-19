# CASE_STUDY.md — building an evaluation harness that gates itself

An original engineering case study of this repository. All numbers are
measured runs recorded under `evals/`; all BLOCKED items are labeled.

## 1. Problem definition

Teams shipping AI agents could answer "does it pass the demo?" but not:
does it succeed *reliably*, *which* failures matter, can we trust the
evaluators, and did yesterday's change regress anything? The harness had to
answer those questions offline (no paid APIs), deterministically, and in CI
— or it would not be used at all.

## 2. Existing approaches

- **τ-bench** (arXiv:2406.12045): final-state equality + pass^k — faithful
  but retail-domain and provider-bound.
- **MT-Bench / LLM-as-judge** (arXiv:2306.05685): scalable judging with
  known biases (position, verbosity, self-preference).
- **LangSmith / Promptfoo / Inspect AI**: strong hosted/CLI platforms,
  each bringing a runtime or SaaS dependency we could not accept for
  offline CI (see `docs/research/FRAMEWORK_COMPARISON.md`).

## 3. Design decisions

| Decision | Choice | Why |
|---|---|---|
| Runtime deps | PyYAML only | offline CI, small attack surface, `pip install -e .` in seconds |
| Failure taxonomy | TEST FAILURE / EVALUATOR ERROR / INFRA FAILURE at the schema level | a crashed judge must never look like a dumb agent |
| Determinism | byte-identical dataset regeneration; run identity = f(agent, benchmark, seed, ablation, dataset) | reproducible gates; measured spread instead of assumed noise |
| Gates | fail-closed (insufficient data/incompatible comparisons refuse) | a 5-case perfect run must not pass a release |
| Judge | deterministic rubric by default, live opt-in with egress allowlist + recorded fallback | no silent paid dependency; no silent judge degradation |
| New evidence source | state-based ticketing suite independent of the reference parser | answer-matching cannot see an agent that "says" but never "does" |

## 4. Implementation highlights

- 8 benchmarks / 320 golden cases / 21 evaluators; 392 tests; 17/17
  self-verifying evidence claims checked in CI (`agent-eval claims`).
- Error-analysis loop: traces → stratified representative failures →
  15-dimension versioned taxonomy labels → promote-to-regression PATCH
  (never an automatic dataset write).
- Reliability: pass^k over repeated trials; per-case success distribution.

## 5. Engineering challenges (the real ones)

1. **Claim drift**: dependabot bumped PyYAML; the evidence-claims registry
   desynced and CI failed (run 241). Fix: constants/docs/fixtures move in
   one commit — enforced twice more during this audit (392-test sync).
2. **Dataset/generator coupling** (F-001): the golden suites' gold and the
   agent parser shared a concept vocabulary. Mitigation: the ticketing
   suite's gold is computed by executing ops through the real store tool;
   manifest v2 records provenance per suite.
3. **Manifest reproducibility**: a hand-upgraded manifest did not match
   what the generator emitted (found by this audit's clean-room check);
   the generator now emits schema v2 natively.

## 6. Evaluation methodology

- Integrity probes (this audit): broken agent → 0/56; large regression →
  GATE FAIL with 7 metrics, exit 1; tiny "perfect" run → fail-closed;
  cross-benchmark gating → INCOMPATIBLE; evaluator crash → EVALUATOR_ERROR,
  never TEST_FAILURE.
- Judge bias family (MT-Bench): order-reversal, verbosity,
  repeated-judgment consistency, self-preference, confident-wrong — all
  green against the rubric judge.
- Statistics cross-validated against scipy: Wilson CI (incl. 0/1 and 1/1
  bounds), exact McNemar (1e-6 agreement), Cohen's kappa edge cases, pass^k
  hand-derived.

## 7. Statistical results (measured)

- react_basic: 50/56 = 89.3%, Wilson 95% CI [78.5%, 95.0%]; pass^3 0.8929.
- ticketing_stateful: 34/40 = 85.0%, CI [70.9%, 92.9%].
- Calibration: κ = 1.0 on 56 labels — **single annotator, labeled as such**;
  not a certification.
- Sample-size discipline: gates fail closed under 10 cases; nonsignificance
  is never read as equivalence.

## 8. Reliability and security

- Fault injection: tool/infra faults, evaluator crashes, read-only
  dashboard 503-on-execute (in-container), non-root multi-stage Docker.
- Egress: network guard blocks new sockets for agent code; judge egress
  allowlist (exact host match), misconfiguration degrades with a recorded
  reason. Honest boundary: in-process guards are not hostile-code
  isolation (THREAT-MODEL says so in those words).
- pip-audit: 0 runtime-dependency advisories; strict secret scan clean.

## 9. Trade-offs

- Scripted backend instead of live models: determinism and $0 CI, at the
  cost of no live-quality numbers (BLOCKED, labeled).
- Python-level sandbox instead of containers-per-case: speed and
  zero-infra, weaker isolation.
- File-based artifacts instead of a database: auditable, diff-able, and
  sized for this workload.

## 10. Limitations and future work

- Live-judge campaign, real-framework adapter validation, independent human
  annotation: BLOCKED on external access; workflows and recording rules are
  in place (see LIMITS.md).
- Statistical power/sample-size calculator: designed, not yet implemented.
- Multi-tenant hosting: explicitly out of scope for this release.
