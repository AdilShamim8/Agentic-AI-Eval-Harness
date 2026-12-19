# SUBMISSION_CHECKLIST.md — v0.3.0 release candidate submission package

## Required submission fields

- **Repository URL**: https://github.com/AdilShamim8/Agentic-AI-Eval-Harness
- **Candidate commit SHA**: see `git rev-parse HEAD` on `main` after the
  audit merge (this audit's branch tip: `docs: submission package` series;
  branched from main `6c98e2b`)
- **Release version**: 0.3.0 (release candidate; pyproject, package
  `__init__`, and CHANGELOG consistent)
- **License**: MIT (LICENSE; dataset provenance records per-suite MIT)
- **Python**: >=3.11 (pyproject `requires-python`); CI matrix 3.11/3.12 on
  ubuntu + windows
- **Runtime dependencies**: PyYAML (the only one)

## Installation instructions

```bash
git clone https://github.com/AdilShamim8/Agentic-AI-Eval-Harness
cd Agentic-AI-Eval-Harness
pip install -e .          # or: pip install -e ".[dev]" for ruff/mypy/pytest
agent-eval validate        # -> VALID: all benchmarks
```

Docker: `docker compose up dashboard` (read-only viewer) — multi-stage,
non-root. See QUICKSTART.md.

## Demonstration commands

See [DEMO_GUIDE.md](DEMO_GUIDE.md) — healthy run → baseline → injected
regression → GATE FAIL (exit 1) → analysis → fix → GATE PASS (exit 0);
~1 minute wall-clock, all outputs from this audit session.

## Architecture documentation

- `docs/ARCHITECTURE.md` (full), `ARCHITECTURE.md` (root summary)
- `diagrams/*.mmd` — architecture, eval-pipeline, regression-flow,
  deployment-model, security-model, trace-lifecycle, versioning-model

## Verified benchmark results (this audit, offline deterministic backend)

| Benchmark | Result | Wilson 95% CI |
|---|---|---|
| react_basic (56) | 50/56 = 89.3% | [78.5%, 95.0%] |
| ticketing_stateful (40) | 34/40 = 85.0% | [70.9%, 92.9%] |
| broken agent (skill 0) | 0/56 = 0.0% | — (integrity probe) |

## CI evidence

ci / eval-gate / security workflows: `success` on main `6c98e2b` (GitHub
API, 2026-12-19) — re-verified per push during this audit; final re-check
recorded in RELEASE_VALIDATION.md after the merge.

## Case study

[CASE_STUDY.md](CASE_STUDY.md) — problem, approaches, decisions,
challenges, methodology, measured results, trade-offs, limits.

## Known limitations

[LIMITS.md](LIMITS.md) — live judge BLOCKED (no endpoint), real frameworks
BLOCKED (offline), single-annotator calibration, pass^k informative only
with live/sampled agents, no multi-tenant hosting.

## Outstanding blockers

1. Authorized live-model endpoint (for live-judge + live-agent campaigns).
2. Real-framework installs (LangGraph/CrewAI/OpenAI SDK) for adapter
   validation beyond stub doubles.
3. Independent human annotators for calibration beyond single-annotator κ.
4. Docker daemon in this sandbox (local build smoke; CI docker-smoke job
   covers it remotely).

## What will NOT be done without authorization

Publishing to PyPI, creating a public GitHub release, merging PRs into
protected branches beyond this audit branch→main flow, deploying the
dashboard beyond localhost, or incurring paid API costs.
