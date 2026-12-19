# RELEASE_VALIDATION.md — v0.3.0 clean-room validation record

The audit performed the release validation on an ISOLATED copy: fresh
`git worktree` + fresh `python -m venv` + no repo state. Commands, exit
codes, and outcomes below are the actual session record.

## Environment

- Worktree: `git worktree add --detach /tmp/cleanroom <tip>` (clean checkout
  of the audit branch)
- Venv: `python3.12 -m venv /tmp/cr_venv`; `pip install -e .` (editable) and
  a second venv for the wheel install
- Platform: Linux x86_64; Python 3.12 (repo floor: >=3.11; CI also covers
  3.11 + windows-latest)

## Executed validation

| # | Command | Outcome |
|---|---|---|
| 1 | `pip install -e .` (clean-room venv) | OK |
| 2 | `python -m build --wheel --sdist` | OK — wheel + sdist built |
| 3 | wheel install in second fresh venv; `agent-eval validate`; `import agent_eval_harness` | VALID; import OK |
| 4 | `python -m pytest tests/` (clean-room) | **392 passed** (after the audit's claims-sync fix; the clean-room check itself caught the 385→392 drift) |
| 5 | `agent-eval validate` | VALID: all benchmarks |
| 6 | `agent-eval claims --fast` | 17/17 verified, 0 failed |
| 7 | `agent-eval run --benchmark react_basic` | 50/56 = 89.3% (CI [78.5, 95.0]) |
| 8 | `agent-eval run --benchmark ticketing_stateful` | 34/40 = 85.0% (CI [70.9, 92.9]) |
| 9 | `python scripts/generate_datasets.py --out /tmp/regen_full` (+ ticketing present) | all 5 pattern hashes byte-identical; manifest v2 EQUAL to tracked |
| 10 | `ruff check src tests scripts` / `ruff format --check` | All checks passed / 169 files already formatted |
| 11 | `mypy src/agent_eval_harness --ignore-missing-imports` | Success: no issues in 68 files |
| 12 | `python -m pytest tests/unit/test_security_basics.py tests/integration/test_harness_and_adapters.py` | 25 passed |
| 13 | `python scripts/scan_secrets.py --strict` | SECRET SCAN: clean |
| 14 | `pip-audit` | no advisories on runtime deps (editable dist skipped; dev-tool advisories outside the runtime closure, noted) |
| 15 | docker-compose.yml parse + Dockerfile review | 3 services; multi-stage; `USER aeh` (non-root); execution smoke covered by CI docker-smoke job (no local daemon in sandbox) |
| 16 | gate dance (regression blocked → fixed → pass) | GATE FAIL exit 1; GATE PASS exit 0 (DEMO_GUIDE.md) |

## Remote CI (GitHub Actions)

- On main `6c98e2b` (pre-merge): ci / eval-gate / security — all `success`
  (GitHub API, 2026-12-19).
- On the audit branch commits: checked per push.
- **Post-merge**: see the "Post-merge verification" section below — the
  merge to main is re-verified via the API before the audit closed.

## Post-merge verification (executed 2026-12-19)

- `git rev-parse origin/main` = `1988a15` (merge commit, audit branch
  merged with --no-ff, authored by Adil Shamim)
- GitHub API on `1988a15`: ci **completed success**, eval-gate **completed
  success**, security **completed success**.

## Verdict

**Release candidate v0.3.0 VALIDATED** for the contexts listed in
FINAL_AUDIT.md §16 (educational / portfolio / local single-operator READY;
internal pilot / single-tenant production CONDITIONALLY READY pending
live-judge + real-framework evidence; public multi-tenant NOT READY).
