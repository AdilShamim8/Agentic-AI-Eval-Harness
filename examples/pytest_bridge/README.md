# pytest bridge example

The smallest way to wire agent-eval into YOUR suite: declare the plugin,
then call the `eval_case` fixture with a benchmark name.

```bash
pytest examples/pytest_bridge -v
```

Requires `pip install -e .` (or the package on PYTHONPATH). `gate=True`
makes the run fail on regression against `configs/gates.yaml`; without
it you get the measured pass rate back as a plain assertion value.
