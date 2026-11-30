# The deep-dive walkthrough — 2 minutes, 5 minutes, whiteboard

The 90 seconds buys the questions; this document is the depth you deliver
when they come. Rehearse it against
[`docs/ARCHITECTURE.md`](../ARCHITECTURE.md) and the diagrams in
[`diagrams/`](../../diagrams/) — the numbered sections below match the
architecture doc so the story never drifts from the system.

---

## The 2-minute version (say it in one breath)

"An agent runs through an **adapter** so any framework looks the same to the
harness. The harness is an **execution environment**: a tool gateway that
mediates every tool call against a permission policy, resource guards,
a verification layer, and a context optimizer — all of them **ablatable**,
which is the experiment knob. The runner replays **hash-pinned golden
cases** one at a time and records a full **trajectory**, not just the final
answer. Twenty **evaluators** — deterministic checks, trajectory and
behavioral metrics, and a κ-calibrated LLM judge — score outcomes. Metrics
aggregate into a run record, gates compare against a committed **baseline**,
and the whole thing exits non-zero in CI when quality drops past your own
thresholds — failing closed on insufficient data. Every run is
**byte-reproducible**: same inputs, same run id, same verdicts."

## The 5-minute version — six beats, in order

Draw the pipeline left to right while talking:

1. **Adapter boundary.** Three teams, three frameworks — LangGraph, OpenAI
   Agents SDK, CrewAI, plain Python. One protocol: task in → action
   stream + result out (D-03). The harness never imports a framework;
   frameworks come to it. That is why a LangGraph breaking release is a
   customer problem, not a platform outage.
2. **The harness is the experimental subject.** Tool gateway (permissions,
   validation, limits, retries), verification layer, context optimizer —
   each can be ablated per run. The ablation study measured what they
   actually earn: removing retry costs −12.5pp on weak agents. Before
   INC-5's fix, retry was *implemented and did nothing* — the study caught
   it.
3. **Determinism as a contract.** Single seeded RNG per case, sha256-
   derived seeds (never `hash()` — INC-2), no wall-clock in scoring,
   sorted-key serialization, run_id = sha256 of a v2 preimage that binds
   benchmark, agent, seed, ablation, dataset digest, case selection, model
   identity (D11). Same experiment → same id, same verdicts, byte-identical
   record.
4. **Evaluation in three families.** Deterministic checks (fast, boring,
   trustworthy), trajectory/behavioral evaluators (the answer *and* how it
   got there), and an LLM judge that is only allowed to matter after
   κ ≥ 0.6 against hand labels — because the first rubric measured 0.082
   and would have agreed with itself all the way to production (INC-4,
   AC-3).
5. **Gates that fail closed.** Thresholds live in `configs/gates.yaml`,
   per-benchmark; insufficient data is a failure, not a pass (D-05).
   Comparisons verify comparability first — benchmark, dataset revision,
   case selection, evaluator set — and refuse to emit numbers for
   incompatible pairs (D12). Deltas come with exact McNemar and a
   bootstrap CI (M6).
6. **Operations are part of the product.** The weekly dashboard is a CLI
   command (`agent-eval status`) because ops said anything not in CI is
   dead on arrival (D-07); the runbook's command sequence is executed by
   the clean-room release validator, so it cannot rot; twelve incidents
   are written down with what changed.

## Whiteboard depth — the questions that follow

**"Where does the run_id preimage come from?"**
sha256 over `benchmark|agent|seed|ablation|dataset_sha|case_selection|
model_identity|extra` (`core/ids.py`). v2 exists because two experiments
differing only in `--limit` collided on one v1 id and silently overwrote
each other — CI's smoke step triggered it every push.

**"What happens when a tool call exceeds limits or permissions?"**
The gateway rejects and the decision goes back to the agent with the
rejection context — validation-aware retry (INC-5). That loop was the
difference between retry being dead weight and the −12.5pp ablation number
being real.

**"How is an evaluator failure kept separate from an agent failure?"**
Three buckets at the schema level: TEST FAILURE / EVALUATOR ERROR /
INFRASTRUCTURE FAILURE (D-06) — `classify_exception` maps exception types
at run time; evaluators run in isolation so one raising never stops the
run. A swallowed evaluator error would masquerade as a TEST FAILURE, which
is why fallbacks are always *recorded* (D14).

**"What's the security model?"**
Belt-and-suspenders, and honest about its boundary: offline tool fixtures,
allowlist + forbidden-arg guards at the gateway, a socket guard that
raises SecurityViolation during agent phases (lifted only in explicit
`guard.allowed()` windows for live judging — D13), injection screening,
secret redaction at export, audit JSONL. Arbitrary user agent code is out
of the sandbox threat boundary — the container (non-root, UID 10001) is
the real boundary, stated in THREAT-MODEL.md.

**"How would you add a new evaluator / tool / framework / backend?"**
Registry subclass (Evaluator), ToolSpec + policy pickup, implement
`AgentAdapter` (three worked examples in `adapters/`), implement
`ModelBackend` and pass `--model spec`. Every extension point is a small
protocol, not a framework adoption.

## The close

End on the meta-point, because it is the differentiator: the harness
grades itself — ablations attribute performance to its own layers,
calibration gates its own judge, the clean-room validator executes its own
runbook, and the incident log audits its own history. **Evaluation
infrastructure must be more trustworthy than the thing it measures, and
the way you get there is by being the first customer of your own product.**
