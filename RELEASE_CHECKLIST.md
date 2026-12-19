# RELEASE CHECKLIST

The LATEST executed checklist is v0.3.0 below; earlier releases keep their
executed records for history.

---

# RELEASE CHECKLIST — v0.3.0 (release candidate)

Executed by hand + `scripts/audit_statistical_validation.py` + the
clean-room worktree procedure (fresh venv, fresh worktree, no repo state).

## Executed validation results (2026-12-19, candidate commit `127fb53` series)

- ✅ **1. clean worktree + fresh venv install** — `git worktree add --detach`
  + `python -m venv`; `pip install -e .` OK
- ✅ **2. package build** — sdist + wheel built (`python -m build`):
  agent_eval_harness-0.2.1 artifacts superseded by 0.3.0 candidates
  (rebuilt after the version bump in the release validation below)
- ✅ **3. wheel install** — fresh venv, wheel-only install:
  `agent-eval validate` -> VALID; import OK
- ✅ **4. full test suite (clean-room)** — 392 passed (after the audit's
  claims-sync fix; the drift itself was caught BY this clean-room check)
- ✅ **5. evaluation smoke** — react_basic 50/56 = 89.3% (Wilson CI
  [78.5%, 95.0%]); ticketing_stateful 34/40 = 85.0%
- ✅ **5b. FDE acceptance workflow** — 16 steps executed end-to-end on a
  clean environment: baseline -> deliberate regression -> GATE FAIL
  (exit 1) -> analysis -> targeted fix -> gate PASS (exit 0)
- ✅ **6. statistical cross-validation** — Wilson CI / exact McNemar /
  Cohen's kappa / pass^k all cross-checked against scipy references +
  hand-derived values (script: scripts/audit_statistical_validation.py)
- ✅ **7. CI workflows** — ci / eval-gate / security all `success` on the
  candidate commit series (GitHub API, verified per push)
- ✅ **8. secret scan (strict)** — clean
- ✅ **9. dataset regeneration** — 5/5 pattern hashes byte-identical AND
  manifest v2 reproduced exactly (ticketing + provenance included)
- ✅ **10. security suite + pip-audit** — 25 security tests passed; no
  advisories on runtime deps (only dev-tool advisories outside the
  dependency closure)
- **OVERALL: RELEASE CANDIDATE VALIDATED** (remote CI re-verified after
  the final merge; see RELEASE_VALIDATION.md)

---

# RELEASE CHECKLIST — v0.2.1 (historical record, executed 2026-09-12)

Executed by `scripts/validate_release.py` against the EXTRACTED zip
(clean-room: fresh directory, no repo state, PYTHONPATH-only install).


## Executed validation results

- Date: 2026-09-12 · Validator: scripts/validate_release.py
- Zip: /home/z/my-project/download/production-agentic-ai-eval-harness-v0.2.1-fde.zip

- ✅ **1. extract zip into clean directory** — 27 top-level entries
- ✅ **2. required files present** — 60 required files verified
- ✅ **3. MANIFEST.sha256 per-file hashes** — all hashes match
- ✅ **4. test suite from extracted source** — ................................ [ 85%]
.....................................                                    [100%]

- ✅ **5. evaluation smoke test (react_basic x6)** — │ Pass rate   │ 6/6 = 100.0%                                                   │
- ✅ **5b. FDE demo clean-room (injected regression -> GATE FAIL -> diagnosis)** — demo complete · 0.9s elapsed · all output above was measured live in this session
- ✅ **6. CI workflows parse (ci/eval-gate/security)** — 3 workflows valid, eval-gate blocking via exit codes
- ✅ **7. final-report numbers match experiments.json** — 6 headline numbers cross-checked
- ✅ **8. secret scan (strict)** — clean
- ✅ **9. dataset regeneration byte-identical** — 5/5 dataset hashes equal
- **OVERALL: RELEASE VALIDATED**
