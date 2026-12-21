# pytest bridge example — see docs and README "run benchmarks as pytest".
# Copy this conftest.py into your own test suite.
#
# The plugin is also shipped as the `agent_eval` pytest11 entry point
# (pyproject.toml), which pytest auto-loads whenever the package is
# pip-installed — the normal user path. Re-declaring it via
# pytest_plugins then double-registers the module under a different name
# and pytest aborts ("Plugin already registered under a different name",
# found live 2026-12-21). This conftest therefore registers the plugin
# ONLY when the entry point has not already done so.
import pytest


@pytest.fixture(scope="session", autouse=True)
def _noop():  # keeps this file a valid conftest for both paths
    yield


def pytest_configure(config):
    # register only if the entry point (name 'agent_eval') is absent
    if not config.pluginmanager.hasplugin("agent_eval"):
        config.pluginmanager.register(
            __import__("agent_eval_harness.pytest_plugin", fromlist=["x"]),
            name="agent_eval",
        )
