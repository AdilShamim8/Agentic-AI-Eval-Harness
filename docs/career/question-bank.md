# Interview question bank — answers with receipts

Every answer is two things: a position you can defend, and the artifact the
position came from. If an interviewer pushes past an answer, the second
column of this file is the depth. Sources: [`DECISIONS.md`](../../DECISIONS.md)
(D-01..D-15), [`INCIDENTS.md`](../../INCIDENTS.md) (INC-1..INC-11),
[`docs/research/07-technology-selection.md`](../research/07-technology-selection.md),
[`docs/fde/03-ACCEPTANCE-CRITERIA.md`](../fde/03-ACCEPTANCE-CRITERIA.md).

---

## A. The hard questions (they test honesty — answer these first)

**"The measured backend is a scripted simulation. Isn't that cheating?"**
No — it's a labeling discipline, and it's the founding decision (D-01).
The honest alternative was not "live numbers": the build environment had no
egress and no keys, so live numbers would have meant *fabricated* numbers.
The platform ships deterministic, reproducible results — every report
labels `model_backend=scripted-policy-v1` — and the live judge client and
adapters exist as implemented-but-unmeasured interfaces, with live
latency/cost/reliability explicitly *Not measured yet* (roadmap N4). The
cost of that honesty is stated in D-01: "we bought honesty at the price of
spectacle."

**"Why not just use DeepEval / promptfoo / Inspect AI?"**
The comparison is done in
[`docs/research/06-open-source-eval-platforms.md`](../research/06-open-source-eval-platforms.md):
each is good at its focus, and the repo borrows deliberately (pytest
ergonomics from DeepEval; seeded determinism from Inspect). The four gaps
none of them fill: harness **ablation** as a first-class experiment,
schema-level **failure taxonomy** (TEST FAILURE vs EVALUATOR ERROR vs
INFRASTRUCTURE FAILURE), a **framework-agnostic adapter protocol** across
LangGraph/OpenAI SDK/CrewAI/custom, and **offline-first reproducibility**
with byte-identical reruns. The answer ends where the survey does: we do
not compete on tracing UIs — Langfuse/LangSmith are complementary.

**"What's the weakest part of the project?"**
Have a real one ready, not a humblebrag. Best answer: the judge's κ = 1.0
is measured against the deterministic rubric backend — a *weaker* claim
than live-model κ, which is exactly why D-04 requires every κ to be
reported with its backend label. Second honest one: single-annotator
calibration (roadmap F3) and single-operator dashboard (D-11/M4) are
labeled limitations, not hidden ones.

**"What would you do differently?"**
The 90-second story keeps this list: hand-label ~150 calibration samples
before writing any rubric (56 was the floor); start the clean-room
validator on day one instead of at release; two-tier run ids
(content-hash canonical + salted display) so determinism and "new file
per run" stop colliding (INC-8).

## B. Design decisions (the "why" questions)

**"Why fail closed on insufficient data?" (D-05)** — A gate that silently
passes on small-n opens under exactly the conditions where regressions
hide. Cost accepted: occasional false blocks on smoke runs — annoying,
correct. `pass_on_insufficient: false`, minimum 10 gated cases.

**"Why one runtime dependency (PyYAML)? Why not pydantic?" (D-02)** —
Customer CI is egress-restricted; every dependency is an install liability
and a supply-chain review. Cost: ~1,500 LOC of hand-rolled
validation/serialization we own ourselves, no pydantic conveniences. For
a platform whose job is reproducibility, version-drift immunity wins.

**"Why adapters instead of deep framework integration?" (D-03)** — Three
teams, three stacks, all fast-moving; deep per-framework instrumentation
dies on the next LangGraph breaking release. The boundary protocol (task
in → action stream + result out) survives. Cost: adapters see behavior
at the boundary only — LangGraph state transitions are invisible.

**"Why is there a web dashboard if D-07 said 'no dashboard'?" (D-11)** —
D-07 was an ops constraint (CI-first, Markdown + JSON), not a religion.
When v0.2.1 users asked for a visual trajectory inspector, the decision
record shows the reconciliation: zero-dependency `http.server` module,
vanilla JS, no npm build — the clean-clone promise survived. Decisions
that can't revisit a constraint when the input changes aren't decisions,
they're dogma.

**"Why sha256-derived seeds and not just `PYTHONHASHSEED=0`?" (D-08)** —
Environment-independent by construction beats "correct if you remember to
set the env var." INC-2 is the receipt: the one-liner nobody thinks about
almost broke the founding guarantee.

**"Why did the run-id preimage change to v2?" (D11)** — v1 let two
experiments differing only in `--limit` collide on one id; the later run
silently overwrote the earlier one — CI's own smoke step triggered it
every push. v2 includes case selection (n + sha over selected ids) and
model identity. Cost: historical ids change; old v1 records are never
overwritten (different hash domain).

**"Why does the gate refuse to compare some runs?" (D12)** — A gate that
compares incomparable evidence (different selection, dataset revision, or
evaluator set) is worse than no gate: it lends its credibility to the
comparison. Now an explicit `GATE INCOMPATIBLE` finding, failing closed.

## C. Statistics questions (eval-flavored roles probe here)

**"Why Wilson intervals and not normal approximations?"** — Pass rates
are binomial proportions; at n=56 the normal approximation misbehaves in
the tails, and CI-grade thresholds sit near the tails. Wilson is honest
at small n, which is the operating regime.

**"Why McNemar and not a two-proportion z-test?"** — The two runs score
the *same* cases; the information is in the discordant pairs, not the
marginals. `agent-eval compare RUN_A RUN_B` reports per-case flips plus
the **exact** McNemar p-value (exact, not χ², because small n again).

**"Why bootstrap CIs on the delta, on top of McNemar?" (M6)** — McNemar
answers "is this change real?" and the bootstrap CI answers "how big is
it, with what uncertainty?" — `bootstrap_delta_ci`, deterministic
percentile method, 10k resamples, fixed seed. It never overrides gate
verdicts; n<30 still fails closed.

**"Why κ and not raw agreement?"** — Raw agreement rewards a lazy judge
that agrees with the prevalence. INC-4 is the receipt: the first rubric
measured κ = 0.082 — near chance — with 24 false negatives from a
verbosity bias, while raw agreement would have looked acceptable. κ = 1.0
on rubric v1.1 (n=56), and AC-3 now forbids any judge from gating CI
before κ ≥ 0.6 is measured on hand labels.

## D. Behavioral questions → STAR stories

All six live in [star-stories.md](star-stories.md) with their artifacts:

- "Tell me about catching a problem others would have shipped" →
  Story 1, the zero-delta ablation (INC-1)
- "Tell me about admitting your work was wrong" → Story 2, κ = 0.082
  (INC-4)
- "Tell me about a subtle bug you're proud of" → Story 3,
  process-salted `hash()` (INC-2)
- "Tell me about debugging a complex system" → Story 4, retry was dead
  weight (INC-5)
- "Tell me about a time CI caught what you missed" → Story 5, Windows
  charmap + CRLF hashing (INC-9/10)
- "Tell me about a hole in your own process" → Story 6, "green on my
  machine" (INC-7/11)

## E. System-design extensions ("how would you scale this?")

Answer with the roadmap's honest conditionals
([PRODUCT_ROADMAP.md](../audits/engineering-review/PRODUCT_ROADMAP.md)) —
each names the *trigger*, not just the work:

- **Parallel dashboard runs (M5):** per-run worker isolation instead of
  the execute lock; requires re-review of the guard model first (D-13's
  in-process network guard is single-threaded by design).
- **SQLite index over run records (F4):** only when run counts make file
  scans slow — today scans are milliseconds and the file-per-run layout
  is grep-able, which operators use.
- **Multi-tenant hosting (F1):** would require OS-level isolation
  (gVisor/namespace per run); Python-level guards are documented in
  THREAT-MODEL.md as not the real boundary — the container is.
- **OTLP exporter (M7):** events are span-shaped by design; the exporter
  is a low-complexity extension at the existing redaction boundary.
- **Live-model measurements (N4):** the contract is tested with doubles;
  a real endpoint turns *Not measured yet* into measured rows in the
  same report tables — no schema change.

The pattern to say out loud: **no speculative infrastructure — each
extension names the condition under which it becomes worth building.**
