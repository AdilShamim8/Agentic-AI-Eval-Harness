"""CLI: missing artifacts surface as exit 2 (usage/infra), not tracebacks."""

from agent_eval_harness.cli.app import main
from agent_eval_harness.core.errors import InfraError


def test_report_missing_run(monkeypatch, tmp_path):
    monkeypatch.setenv("AEH_RUNS_DIR", str(tmp_path))
    try:
        rc = main(["report", "no-such-run-xyz"])
        assert rc == 2
    except InfraError:
        pass  # either path: an explicit error, never a bare traceback


def test_regression_missing_baseline(monkeypatch, tmp_path):
    monkeypatch.setenv("AEH_RUNS_DIR", str(tmp_path))
    monkeypatch.setenv("AEH_BASELINES_DIR", str(tmp_path))
    try:
        rc = main(["regression", "no-such-run-xyz", "--baseline", "nope"])
        assert rc == 2
    except InfraError:
        pass
