# STAR stories — from the incident log, not from imagination

The field guide: interviewers score depth, and depth is only credible when
the story has artifacts behind it. Every story below is a real incident from
[`INCIDENTS.md`](../../INCIDENTS.md), told in STAR form, with the artifact
you can open live if asked. Rehearse the two-sentence version of each; the
artifacts are the follow-up depth.

The one-line version of this file: **six stories, one theme — when a number
looked wrong, I treated the measurement as the bug report.**

---

## 1. The zero-delta ablation (INC-1) — rigor over results

**Question it answers:** "Tell me about a time you caught a problem others
would have shipped."

- **S:** The ablation study — the centerpiece experiment attributing
  performance to harness capabilities — returned *identical* pass rates for
  the "full" and "no-retry" profiles. Zero deltas everywhere: ready to
  publish as "retry doesn't matter."
- **T:** Decide whether the finding was real or the experiment was broken —
  before anyone acts on "retry is dead weight."
- **A:** Treated the impossible number as a bug report. Traced the config
  path: the benchmark YAML's `ablation:` field silently overrode the CLI
  flag, so all four "different" profiles ran one config. Fixed with an
  explicit precedence rule (CLI > benchmark YAML > default) and made every
  experiment script *assert the profiles actually differ* before trusting
  results.
- **R:** The real number emerged: removing retry costs **−12.5pp** on weak
  agents (recovery 100%→50%). The lesson became a project rule: an experiment
  harness that cannot detect its own misconfiguration will manufacture
  confident nonsense.
- **Live evidence:** `INCIDENTS.md` INC-1 · ablation table in
  [`README.md`](../../README.md) ("What's measured") · precedence rule in
  `src/agent_eval_harness/runner/runner.py` ("explicit override wins over
  benchmark default") · ablation tests in
  `tests/integration/test_harness_and_adapters.py`.

## 2. κ = 0.082 — publish the failing number (INC-4)

**Question it answers:** "Tell me about a time you had to deliver bad news /
admit your work was wrong."

- **S:** The LLM judge needed human validation before gating CI. Calibration
  against 56 hand labels returned Cohen's κ = **0.082** — statistically
  chance-level agreement, with 24 false negatives.
- **T:** Either fix the judge or pull judge verdicts out of gating — no
  third option where a broken judge silently gates merges.
- **A:** Diagnosed the disagreement: the rubric rewarded answers that merely
  *contained* the gold answer plus padding; humans marked verbose non-answers
  as failures. The judge wasn't broken — its rubric measured the wrong
  thing. Wrote rubric v1.1 (containment semantics + conciseness check),
  re-calibrated to **κ = 1.000 (n=56)**, kept the failed v1.0 rubric in
  `prompts/` history, and encoded the rule as acceptance criterion AC-3:
  **no judge verdict gates anything until κ ≥ 0.6 is measured on hand
  labels.** The failed v1.0 measurement is documented, not hidden — the
  acceptance record (AC-3) carries both numbers side by side.
- **R:** The gate's trust model is now explicit and self-enforcing — the
  same calibration experiment that caught the failure now guards against
  the next one.
- **Live evidence:** `INCIDENTS.md` INC-4 · `evals/calibration/hand_labels.csv`
  · `make calibrate` · AC-3 in `docs/fde/03-ACCEPTANCE-CRITERIA.md` ·
  the anti-verbosity rule in `prompts/judge_answer_correctness_v1.md`.

## 3. Process-salted `hash()` (INC-2) — the one-liner nobody thinks about

**Question it answers:** "Tell me about a subtle bug you're proud of
finding."

- **S:** The platform's founding guarantee — same inputs, byte-identical
  outputs — broke: dataset regeneration produced different case ordering in
  a fresh process, and with it the same run could flip verdicts.
- **T:** Find the nondeterminism source in a codebase whose whole point is
  determinism.
- **A:** Traced the RNG seeding to Python's built-in `hash()` — salted
  per-process (`PYTHONHASHSEED`), so every new interpreter got a different
  "seed." Replaced all seeding with sha256-derived integers and added a
  regeneration test that byte-compares the committed files.
- **R:** Datasets regenerate byte-identically across processes and machines
  (now a CI assertion), and the runbook gained a severity-1 escalation class
  for determinism violations.
- **Live evidence:** `INCIDENTS.md` INC-2 · byte-identical regeneration test
  (`pytest tests/integration/test_runner_e2e.py -k regenerates`) · runbook §severity-1.

## 4. Retry was dead weight (INC-5) — "implemented" is not "works"

**Question it answers:** "Tell me about debugging a complex system where the
cause was non-obvious."

- **S:** Failure-recovery pass rate sat at **50%** with retry enabled and
  tools healthy — the capability looked implemented and did nothing.
- **T:** Find why recovery didn't recover before running the ablation study
  that would measure retry's value.
- **A:** Traced a failed case: after a wrong-tool rejection, retry re-queued
  the *same* decision — the agent deterministically repeated its mistake
  until the step limit ate it. Built validation-aware retry: the re-queued
  decision carries the rejection context so the policy can choose
  differently.
- **R:** Recovery went to **100% with retry, 50% without** — which is
  exactly the −12.5pp the ablation study later measured. Recovery behavior
  also became its own evaluator.
- **Live evidence:** `INCIDENTS.md` INC-5 · `agent-eval ablate
  --benchmark failure_recovery` · ablation numbers in `README.md`.

## 5. Windows charmap crash + CRLF hash mismatch (INC-9, INC-10) — cross-platform discipline

**Question it answers:** "Tell me about a time CI caught what you missed."

- **S:** Adding `windows-latest` to the CI matrix surfaced two failures the
  Linux runs could never show: a `UnicodeEncodeError` on CLI symbols (`→`,
  `κ`) under Windows codepage cp1252, then dataset SHA-256 mismatches when
  git's default CRLF checkout changed the byte stream being hashed.
- **T:** Make "deterministic and verifiable" true on every OS, not just the
  one I develop on.
- **A:** UTF-8 stream reconfiguration at CLI entry (`sys.stdout.reconfigure`);
  repository-level `.gitattributes` (`* text=auto eol=lf`) plus explicit
  byte-level newline normalization in `dataset_sha256()` — because you cannot
  assume the checkout matches the bytes you committed.
- **R:** Cryptographic dataset integrity verifies identically on
  Windows/Linux/macOS across the full matrix; the matrix stays as the guard
  (it caught INC-11 within minutes of a later push, too).
- **Live evidence:** `INCIDENTS.md` INC-9/INC-10/INC-11 · `.gitattributes` ·
  `src/agent_eval_harness/registry/datasets.py` · CI matrix in
  `.github/workflows/ci.yml`.

## 6. "Green on my machine" is not a guarantee (INC-7, INC-11)

**Question it answers:** "Tell me about a time your own verification process
had a hole."

- **S:** Twice, tests that passed locally failed elsewhere: the `eval_case`
  fixture vanished on a clean clone (the plugin only loaded via the pip
  entry point), and later a CI run failed at *collection* — a test imported
  shared doubles via `tests.unit.`, which only resolves when the repo root is
  on `sys.path` (true under `python -m pytest`, false under script-mode
  `pytest -q`).
- **T:** Turn "works from a clean clone with one command" from a README
  claim into a machine-checked guarantee.
- **A:** Declared `pytest_plugins` explicitly in `tests/conftest.py`; made
  the new test self-contained like every other file; then re-verified under
  *both* interpreter entry points and added the **raw-tree CI job** — the
  suite run with no install at all — as the permanent guard.
- **R:** The clean-clone guarantee is enforced on every push, and every
  later push in that session was gated on script-mode `pytest -q` locally
  before pushing. The rule that fell out: verify with the same entry point
  CI uses.
- **Live evidence:** `INCIDENTS.md` INC-7/INC-11 · the `raw-tree` job in
  `.github/workflows/ci.yml` · `tests/conftest.py`.

---

## The closing line the stories set up

Eight of the twelve incidents were found by the platform's own verification
machinery — validation rules, the calibration experiment, the clean-room
validator, the multi-OS CI matrix — not by luck. That ratio *is* the product
pitch: **agents fail quietly; the harness's job is to make the quiet loud.**
The incident log applies that argument to itself first.
