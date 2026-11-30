# Environment variables reference

Grepped from the source, so this table cannot lie about what is read where.

| Variable | Read in |
|---|---|
| `AEH_BASELINES_DIR` | `src/agent_eval_harness/core/paths.py` |
| `AEH_BASELINE_AUTHOR` | `src/agent_eval_harness/cli/app.py` |
| `AEH_BENCHMARKS_DIR` | `src/agent_eval_harness/registry/registry.py` |
| `AEH_GATES_CONFIG` | `src/agent_eval_harness/regression/engine.py` |
| `AEH_JUDGE_BACKEND` | `src/agent_eval_harness/evaluators/llm_judge/judge.py` |
| `AEH_PROMPTS_DIR` | `src/agent_eval_harness/evaluators/llm_judge/judge.py` |
| `AEH_REPO_ROOT` | `src/agent_eval_harness/reporting/claims.py` |
| `AEH_RUNS_DIR` | `src/agent_eval_harness/core/paths.py` |
| `JUDGE_MODEL` | `src/agent_eval_harness/evaluators/llm_judge/judge.py` |
| `OPENAI_API_KEY` | `src/agent_eval_harness/evaluators/llm_judge/judge.py` |
| `OPENAI_BASE_URL` | `src/agent_eval_harness/evaluators/llm_judge/judge.py` |

Notes on the load-bearing ones:

- **Deployment**: `AEH_RUNS_DIR` / `AEH_BASELINES_DIR` relocate artifacts
  (the Dockerfile declares both); `AEH_WEB_EXECUTION` selects dashboard
  execution mode (`in-process` serialized, or `process` isolated — M5/D17).
- **Judge**: `OPENAI_BASE_URL` + key variables point the live judge client
  at any OpenAI-compatible endpoint; egress is operator-configured and
  host-allowlisted (M1).
- **Determinism caveat**: none of these variables participate in the run-id
  preimage except through the model identity they configure — changing a
  path never changes a run's identity, changing a seed always does.
