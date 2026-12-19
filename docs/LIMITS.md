# LIMITS.md — known limitations and their evidence status

One page, no hedging: what this harness does NOT do, and the status of each
gap. Anything not listed here and not in REQUIREMENTS_TRACEABILITY.md should
be treated as unverified by the reader.

## Hard external blockers (BLOCKED — needs access, never faked)

| Limitation | Status | What unblocks it |
|---|---|---|
| Live-model judge measurements | BLOCKED — LiveJudge implemented and contract-tested; "Not measured yet" recorded everywhere a number would appear | an authorized OpenAI-compatible endpoint + budget |
| Real-framework adapter validation (LangGraph, CrewAI, OpenAI Agents SDK) | BLOCKED — adapters run gateway-mediated; unit/integration tests use stub interface doubles; adapter headers state "support status of a real graph: Not measured yet" | framework installs in a networked environment |
| Independent human annotation for judge calibration | BLOCKED — κ = 1.0 exists but on 56 single-annotator labels, and the report says `limitation: single annotator` in the output itself | ≥2 real reviewers (simulated annotators are forbidden) |
| Local Docker build smoke | BLOCKED — no docker daemon in the audit sandbox; CI `docker-smoke` job covers compose validation, image build, both deployment modes, and the 503 refusal remotely | a daemon (or rely on the CI job, which is green) |

## Design limits (deliberate, documented)

- **Scripted deterministic backend**: the offline contract means live-model
  quality is not measured by this repo's own runs. pass^k equals the mean
  pass rate on the scripted backend by construction; it becomes informative
  with live or sampled agents.
- **In-process guards are not hostile-code isolation**: THREAT-MODEL.md
  states it in those words; OS/container isolation is the real boundary.
  The tool sandbox is a *discipline* boundary, not a *hostile-code* boundary.
- **Dashboard is a localhost read-only viewer**: no auth layer; do not
  expose it publicly without adding authentication/authorization and a
  deployment review (SUBMISSION_CHECKLIST records this).
- **Statistical scope**: Wilson CI, exact McNemar, kappa, bootstrap are
  cross-validated (scipy + hand-derived); power/sample-size calculation is
  designed but NOT IMPLEMENTED. Nonsignificance is never read as equivalence;
  a perfect small-sample score is never called reliability.
- **Single-node scale**: performance measured on one machine (56 cases in
  0.05 s, 22.6 MiB RSS); no distributed or large-suite claims are made.
- **Dataset provenance**: all datasets are synthetic and MIT-licensed within
  the project (manifest v2 records this per suite); they are not customer
  traffic and are never presented as such. The 5 pattern suites share domain
  semantics with the reference parser (documented, F-001); the ticketing
  suite exists specifically to be independent of it.

## Not implemented (future work, prioritized in FINDINGS-2026-12.md)

- Statistical power/sample-size calculator (B-09).
- NIST AI 600-1 row-level threat-model mapping (B-07; registered, partial).
- RAG metric family (B-06), GateStatus enum + JUnit emitter (B-04), SLO
  catalog (B-10).

## Reading rule

If a claim is not backed by a green CI run, an `evals/` artifact, or a
file cited in REQUIREMENTS_TRACEABILITY.md with a command to reproduce it,
treat it as an aspiration, not a result.
