# FRAMEWORK_COMPARISON.md — how this harness differs from the evaluation tools we inspected

> Purpose: position the harness against tools we actually opened (see
> SOURCE_REGISTER.md for the access stamps). No tool was cloned; principles
> were borrowed with attribution and adapted to our offline, stdlib-first
> contract.

| Dimension | Agentic-AI-Eval-Harness (this repo) | Inspect AI (AISI) | Promptfoo | LangSmith | τ-bench |
|---|---|---|---|---|---|
| Access model | Offline, no paid APIs, single runtime dep (PyYAML) | Python framework, 20+ providers, own runtime | Node CLI + web UI | Hosted SaaS + SDK | Research benchmark |
| Core unit | Benchmark YAML + golden case + evaluator registry | Task (dataset/solver/scorer composition) | Prompt + provider config | Example + evaluator | Task + user-simulator + DB state |
| Determinism contract | Byte-identical dataset regeneration, semantic run identity | Not the primary contract | Not the primary contract | Not the primary contract | Final-state equality per trial |
| Reliability metric | pass^k over repeated trials (this upgrade), pass-rate gates | Per-run scores | Pass-rate thresholds | Feedback scores | pass^k (origin) |
| LLM judge | Deterministic rubric judge by default; live opt-in; calibration required before gating | Scorer composition; LLM scorers optional | LLM assertions optional | LLM-as-judge first-class | n/a (state check) |
| Judge bias handling | Position/verbosity/self-preference probes + order reversal (this upgrade) | Not built-in | Not built-in | Not built-in | n/a |
| Statistics | Wilson CI, exact McNemar, deterministic bootstrap, power calculator (this upgrade) | Aggregations | Thresholds | Basic | pass^k + mean |
| Failure classification | TEST FAILURE vs EVALUATOR ERROR vs INFRASTRUCTURE FAILURE at schema level | Exceptions | Test failure | Errors | Task failure |
| Regression gates | Fail-closed CLI gate, INSUFFICIENT EVIDENCE/INCOMPATIBLE BASELINE outcomes (this upgrade) | None | --fail-on-error, exit codes | Comparison view (UI) | n/a |
| CI integration | pytest plugin + CLI + GitHub Actions, no-egress | CLI | GitHub/GitLab/etc. + JUnit/JSON outputs | CI via SDK | n/a |
| Sandbox for untrusted code | Subprocess isolation, network guard (documented as not a hostile-code sandbox) | Docker/K8s/Modal sandboxes | Docker optional | n/a | n/a |
| Telemetry | OTLP export, GenAI-aligned attributes (this upgrade pins the -dev snapshot) | Inspect logging/viewer | n/a | Tracing first-class | n/a |
| Cost | Free offline; live runs opt-in with budgets | Free framework; provider costs | Free CLI; provider costs | Paid SaaS | Provider costs |
| When we fit | Offline regression gates for scripted/deterministic agents, CI, deterministic-first evaluation | Frontier model evals needing provider matrix | Prompt iteration in Node stacks | Team platforms wanting hosted UX | Research measurement of consistency |

Borrowed-with-attribution list (principle → origin → our adaptation):
1. pass^k and state-based success — τ-bench (arXiv:2406.12045) → trials path in `runner/experiments.py` + stateful suite in `datasets/`.
2. Judge bias probes (position/verbosity/self-preference) — MT-Bench (arXiv:2306.05685) → `analysis/` probe fixtures against the rubric judge.
3. Fail-closed CI gates + JUnit output — Promptfoo CI/CD docs → `regression/engine.py` exit codes (kept) + JUnit emitter (new).
4. Offline/online evaluation split + pairwise mode — LangSmith docs → design doc `docs/ops/continuous-eval.md` (local simulation only).
5. GenAI telemetry conventions — OTel semantic-conventions-genai → `observability/otlp.py` attribute names pinned to the `-dev` snapshot with a version gate.
6. Dataset-quality discipline (vetted subsets, hashes) — SWE-bench Verified lesson → dataset manifests with hashes, contamination checks.
7. Risk taxonomy mapping — NIST AI 600-1 (July 2024) → THREAT-MODEL.md NIST cross-reference.

Non-adoptions (deliberate): Inspect's provider matrix (violates offline/no-egress contract); LangSmith hosted UX (SaaS); SWE-bench task set (resource-intensive, not our domain); τ-bench dataset itself (licensing/interface differences — we implement its *metric*, not its tasks).
