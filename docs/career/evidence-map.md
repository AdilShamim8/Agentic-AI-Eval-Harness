# Evidence map — claim → artifact → command

The founding rule is *no fabricated results*, and this file is where that
rule meets the interview: every claim below has an artifact and a command.
The counts are **machine-enforced** — `agent-eval claims` re-verifies them
against the tree on every push (CI-blocking), so this map cannot outlive
the truth it describes. If `agent-eval claims` fails, fix the docs and the
registry constants in the same commit.

| Claim | Artifact | Verify with |
|---|---|---|
| 280 verified golden cases, 5 patterns | datasets/ + manifest | `python scripts/generate_datasets.py` (prints verification) |
| Full-suite scores + CIs | evals/results/experiments.json | `make experiments` |
| Ablation attribution | same + docs/final-report.md §3 | `make ablate` |
| Judge κ 0.082 → 1.0 | evals/calibration/hand_labels.csv | `make calibrate` |
| Same-seed repro 0.0pp | evals/results/experiments.json | `make repro` |
| Regression gate fails bad agents | evals/baselines/main.json | e2e test `test_cli_regression_gate_flow` |
| 310 tests green | tests/ | `make test` |
| Secret-clean repo | — | `make security` |
| CI gates wired (Ubuntu + Windows) | .github/workflows/ | yaml valid; commands = Makefile targets |
| Byte-identical dataset regeneration | tests/integration | `pytest -k regenerates` |
| Zero-dep Web Dashboard & API | src/agent_eval_harness/web/ | `pytest tests/unit/test_web_server.py` |
| Containerized deployment | Dockerfile, docker-compose.yml | `docker compose config` |
| Cross-platform determinism | .gitattributes, datasets.py | `pytest tests/integration/test_runner_e2e.py` |
| Baseline carries attribution | evals/baselines/main.json | `agent-eval baseline list` |
| Every number this map asserts | claims registry (13 checks) | `agent-eval claims` (exit 1 on drift) |
