# Make targets reference

The Makefile mirrors every CI command 1:1 — "verify locally exactly what CI
runs" is the contract (TAB-indented recipes; see dc1561d for what happens
otherwise).

| Target |
|---|
| `install` |
| `dev` |
| `lint` |
| `format` |
| `type` |
| `test` |
| `test-fast` |
| `test-smoke` |
| `validate` |
| `eval-smoke` |
| `eval-full` |
| `ablate` |
| `calibrate` |
| `repro` |
| `gate` |
| `experiments` |
| `demo` |
| `status` |
| `serve` |
| `docker-build` |
| `docker-run` |
| `security` |
| `package` |
| `validate-release` |
| `clean` |

## The ones CI actually runs (the blocking set)

- `make validate` — benchmarks + datasets validate
- `make test` / `make test-fast` — full suite / non-e2e subset
- `make gate` — regression gate vs the committed baseline (exit 1 blocks)
- `make security` — secret scan + security suite
- `make eval-smoke` / `make eval-full` — benchmark smoke / full runs
- `make experiments` — the measured-results suite behind the README table
- `make demo` — the 90-second FDE demo incl. an injected regression the gate
  catches live
- `make claims` — evidence claims: docs vs tree (added with the claims
  registry)
