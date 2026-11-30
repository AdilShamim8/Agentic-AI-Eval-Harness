import os
import sys

# ensure repo-local src wins even without editable install (clean-room runs)
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

# Subprocess-based tests spawn `sys.executable -m agent_eval_harness...` with
# `env=dict(os.environ)`; without exporting PYTHONPATH those children cannot
# import the package on a raw tree (no editable install), which broke the
# README guarantee "the raw tree tests green even without pip install" in
# test_env_paths.py::test_cli_run_respects_env_runs_dir and
# test_cli_status.py::test_cli_subprocess_without_rich. Export the same
# repo-local src so children resolve the package exactly like this process.
_existing = os.environ.get("PYTHONPATH", "")
if SRC not in _existing.split(os.pathsep):
    os.environ["PYTHONPATH"] = SRC + (os.pathsep + _existing if _existing else "")


# load the agent_eval pytest plugin safely so benchmarks run from a clean
# clone without an editable install, while avoiding double-registration conflicts
def pytest_configure(config):
    if not config.pluginmanager.has_plugin("agent_eval") and not config.pluginmanager.has_plugin(
        "agent_eval_harness.pytest_plugin"
    ):
        import agent_eval_harness.pytest_plugin as plugin

        config.pluginmanager.register(plugin, name="agent_eval")
