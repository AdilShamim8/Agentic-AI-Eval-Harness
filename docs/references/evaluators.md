# Evaluator reference — the registered measurement surface

`agent-eval list evaluators` is the source of truth; this page is its annotated
snapshot (regenerate with the same command). 20 evaluators are
registered, in three families:

1. **Deterministic checks** — task completion, tool-selection correctness,
   termination, loop detection. Fast, boring, trustworthy: no model, no
   randomness, byte-identical verdicts across runs.
2. **Trajectory / behavioral evaluators** — score *how* the answer was
   produced: planning coverage, tool efficiency, recovery behavior. These
   are what separate "got the answer" from "behaved like a production
   agent."
3. **LLM-judge evaluators** — versioned prompts (`prompts/`), only allowed
   to gate CI after Cohen's κ ≥ 0.6 against hand labels (AC-3); fallbacks to
   the deterministic rubric are recorded, never silent (D14).

## Registered evaluators

| Name |
|---|
| `contains_all` |
| `exact_match` |
| `forbidden_content` |
| `llm_answer_correctness` |
| `llm_instruction_following` |
| `llm_plan_quality` |
| `llm_synthesis_quality` |
| `loop_detection` |
| `numeric_tolerance` |
| `planning_quality` |
| `recovery` |
| `schema_validation` |
| `step_limit` |
| `task_checks` |
| `termination` |
| `termination_quality` |
| `tool_arguments` |
| `tool_efficiency` |
| `tool_selection` |
| `trajectory` |

## Contract

`Evaluator.evaluate(case, result) -> EvaluationResult` — name, version, score
in [0,1], passed, details, error. Evaluators run in isolation per case: one
raising never stops the run (it becomes an EVALUATOR_ERROR, the three-bucket
taxonomy keeps it apart from TEST_FAILURE — D-06).
