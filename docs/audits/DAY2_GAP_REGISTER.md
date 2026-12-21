# Day-2 Gap Register — Agentic AI Eval Harness (2026-12-21)

**Baseline:** `main` @ `f6ecf10e` (269 commits) · 389 passed / 3 failed.
**Auditor:** autonomous P0 mission (§2 of the brief).

## Baseline observations verified against source

| Brief's observation | Verified reality | Verdict |
|---|---|---|
| 263 commits | 269 on `main` | superseded (brief predates dependabot merges) |
| 392 documented tests | 392 collected at baseline | ✅ |
| 8 documented benchmarks | 8 registered | ✅ |
| 320 documented evaluation cases | 320 across 6 datasets, all sha256 hashes verify (CRLF-normalized) | ✅ |
| 5 built-in agent patterns | 6 (react, plan_execute, map_reduce, supervisor, swarm + ticketing) — plus adapters | count drift |
| Existing CLI and pytest integration | present | ✅ |
| Docker execution modes | compose runner + dashboard | ✅ |
| Regression gates, statistical comparisons, baseline governance, lineage, observability interfaces, deterministic backend | present | ✅ |
| LangGraph/OpenAI Agents/CrewAI "stub-tested" | **confirmed — zero real-framework tests; adapter docstrings said "Not measured yet"** | ✅ confirmed |
| Live LLM evaluation "not measured" | confirmed | ✅ |
| README contains inconsistent evaluation dataset counts | README counts now 392 tests vs claims-registry — the counts agree at baseline; **the real inconsistency: three red tests** from a stale PyYAML claim | **verified with root cause** |

## Gap register

| Gap ID | Evidence | Affected files | Severity | Root cause | User impact | Solution | Acceptance criteria | Status |
|---|---|---|---|---|---|---|---|---|
| **G1** | 3 failing tests: claims gate red | `reporting/claims.py`, 3 test files | **P0** | claim hardcoded `PyYAML>=6.0.4` literal; dependabot bumped to 6.0.5 the same day | broken main; contributors see red CI | validate the invariant (one dep, PyYAML >= floor) | claims 17/17; 3 tests green | **FIXED (4c5ec33)** |
| **G2** | No test anywhere executes an installed LangGraph; adapter docstring "Not measured yet" | adapters, tests | **P0 (mission §4)** | stubs only | users cannot trust the LangGraph path | install + real execution tests | real graph runs via harness | **FIXED (befd88e) — found+fixed a real adapter event-shape bug** |
| **G3** | Same for OpenAI Agents SDK | adapters | **P0 (mission §5)** | stubs only | SDK unusable (import name wrong!) | real SDK execution tests | real agent runs via harness | **FIXED (0504e61) — import-name bug + tool-name bug both found+fixed** |
| **G4** | Same for CrewAI | adapters | **P0 (mission §6)** | stubs only | no verification | real crew tests + honesty metadata | real crew runs + tool_visibility emitted | **FIXED (7dee75f)** |
| **G5** | Adapter docstrings/README still say "Not measured yet" while real tests now exist | docs | medium | predates today | users see stale status | sync docs + compatibility matrix | matrix exists, statuses accurate | **this commit** |
| **G6** | No written compatibility matrix with tested versions | docs | medium (mission §4 acceptance) | never built | framework users guess | `docs/COMPATIBILITY_MATRIX.md` | matrix with tested versions + found defects | **this commit** |
| **G7** | Test-count claim is hand-synced (3 edits today) | `claims.py`, README | medium | manual process | count drift on every test addition | (future) derive at claims-collection time | — | proposed |
| **G8** | CLI commands not yet re-verified this mission | CLI | medium | — | — | §10 roll | all 15 run | pending |
| **G9** | Statistics not cross-checked vs independent reference this mission | analysis | medium | — | — | §7 roll | cross-check passes | pending |
| **G10** | Website/docs status of "live LLM evaluation" | README | info | honest label | none | keep "not measured" label | — | verified (kept) |

Classification legend per mission §2: G1–G6 **verified** (fixed or delivered);
G7 **proposed**; G8/G9 **in progress**; G10 **verified informational**.
