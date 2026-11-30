# Interview selection (the career kit as an engineering artifact)

## Why
An interview about a project is an audit of the project's claims — and the
same rule that governs every number in the platform governs the career
kit: no fabricated results. A stale "132 tests" in a story you tell out
loud is a fabricated result with a delay.

## How
`docs/career/` is a designed kit, machine-checked like everything else:

- **interview-narrative.md** — the 90-second story (the entry point).
- **evidence-map.md** — claim → artifact → command, one row per
  interview answer; CI-enforced via the claims registry.
- **star-stories.md** — six behavioral stories, each a REAL incident
  (INC-1/2/4/5/9/10/7/11) with its artifact links.
- **question-bank.md** — the hard questions first (scripted backend,
  DeepEval-vs-us, weakest part), each answer citing its decision record.
- **deep-dive.md** — 2-minute / 5-minute / whiteboard walkthroughs
  matched to the architecture doc's numbering, so the story cannot drift
  from the system.

The claims registry verifies the kit itself: file presence with
substance floors, engagement-record completeness (docs/fde/), and every
relative doc link resolving.

## Trade-offs
- Hand-written but machine-checked docs (not generated): generation would
  guarantee consistency at the cost of the human argument — and the
  argument is the point.
- Substance floors (min line counts), not frozen content: stories grow,
  the checks grow with them.

## Failure modes
- Link rot in the kit — caught per-push (`doc_links` claim).
- A story drifting from the incident log — STAR stories quote the log's
  own numbers; the registry pins the incident count.

## Experimental evidence
`agent-eval claims` (interview_kit, engagement_record, doc_links claims);
CI #105+ runs the kit checks on every push, Windows included.
