"""Paths: AEH_BASELINES_DIR relocates the default baselines directory."""

from agent_eval_harness.core.paths import default_baselines_dir


def test_env_override(tmp_path, monkeypatch):
    monkeypatch.setenv("AEH_BASELINES_DIR", str(tmp_path))
    assert default_baselines_dir() == str(tmp_path)
