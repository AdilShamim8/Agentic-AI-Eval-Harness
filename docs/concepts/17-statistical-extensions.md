# Statistical extensions

## Why
A regression gate that cannot say "how sure are we?" is a coin flip with a
green checkmark. At n=56 the tails are where the thresholds live, and
small-n is the operating regime of every smoke run.

## How
- **Wilson intervals** on every pass rate (not the normal approximation,
  which misbehaves in the tails at this n).
- **Exact McNemar** on run-vs-baseline flips (the runs score the *same*
  cases; the information is in the discordant pairs, not the marginals).
- **Bootstrap delta CIs** (roadmap M6): `bootstrap_delta_ci` — deterministic
  percentile bootstrap, 10k resamples, fixed seed — reported by
  `agent-eval compare` beside McNemar, answering "how big is the change,
  with what uncertainty?"
- **Fail-closed**: n below the gate minimum is INCONCLUSIVE and fails CI
  (D-05). Uncertainty is never averaged away; it blocks.
- **κ, not raw agreement**: the judge's calibration metric rewards only
  agreement beyond chance (INC-4's κ = 0.082 lesson).

## Trade-offs
- Bootstrap never overrides gate verdicts: it decorates them. A wide CI on
  a gate-passing delta is information for the reviewer, not a veto.
- Sequential testing for long-running evaluation remains open (roadmap M6
  tail); with the current CI-fast suite it is not the bottleneck.

## Failure modes
- Reading a bootstrap CI as a p-value — the docs repeat: McNemar answers
  "is it real?", the CI answers "how big?".
- Small-n Wilson intervals used to *pass* marginal improvements — gates
  threshold on the point estimate with the interval displayed beside it.

## Experimental evidence
`tests/unit/test_bootstrap_ci.py` (10k resamples, fixed seed, n<30
fail-closed); every report table carries the Wilson CI; `agent-eval
compare` output shows both tests live.
