"""Claims: AEH_REPO_ROOT overrides root resolution exactly."""

from agent_eval_harness.reporting.claims import _repo_root


def test_env_override(tmp_path, monkeypatch):
    monkeypatch.setenv("AEH_REPO_ROOT", str(tmp_path))
    assert _repo_root() == tmp_path.resolve()
