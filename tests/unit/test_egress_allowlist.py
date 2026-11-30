"""Judge egress allowlist (roadmap M1) — unit tests.

The live judge posts case tasks, gold references, and agent answers to
OPENAI_BASE_URL. These tests pin the security contract:

- the default allowlist is exactly the documented default endpoint
- allowlist entries are exact host[:port] matches (no suffix tricks)
- a disallowed host NEVER reaches the transport: the judge degrades to the
  deterministic rubric with the reason recorded (fail closed, no error)
"""

import json

from agent_eval_harness.core.schemas import AgentRunOutcome, TestCase, Trajectory
from agent_eval_harness.evaluators.llm_judge.judge import LiveJudge
from agent_eval_harness.security.egress import (
    DEFAULT_ALLOWED_JUDGE_HOSTS,
    allowed_judge_hosts,
    is_allowed_judge_host,
    judge_host,
)

# Local doubles (do NOT import from a sibling test module: `from tests.unit...`
# only resolves when the repo root is on sys.path — true under `python -m
# pytest`, false under CI's script invocation `pytest`, which broke collection
# in ci runs #89/#90). Every test file in this suite is self-contained.


def _c() -> TestCase:
    return TestCase(
        id="c",
        pattern="react",
        category="normal",
        task="t",
        expected={"answer": {"type": "numeric", "value": 1}, "max_steps": 12},
    )


def _o() -> AgentRunOutcome:
    traj = Trajectory()
    traj.plan = []
    return AgentRunOutcome(case_id="c", ok=True, final_answer="1", trajectory=traj)


def test_default_allowlist_is_the_documented_endpoint():
    assert DEFAULT_ALLOWED_JUDGE_HOSTS == "api.openai.com"
    assert allowed_judge_hosts(env={}) == ["api.openai.com"]


def test_env_allowlist_parses_multiple_hosts_and_ignores_empties():
    env = {"AEH_JUDGE_ALLOWED_HOSTS": " gw.internal , api.openai.com ,,  "}
    assert allowed_judge_hosts(env=env) == ["gw.internal", "api.openai.com"]


def test_exact_host_match_no_suffix_tricks():
    assert is_allowed_judge_host("https://api.openai.com/v1", env={})
    # attacker suffixes must NOT match a suffix-based check
    assert not is_allowed_judge_host("https://api.openai.com.attacker.tld/v1", env={})
    assert not is_allowed_judge_host("https://evil-api.openai.com/v1", env={})
    # unparsable / empty hosts fail closed
    assert not is_allowed_judge_host("", env={})
    assert not is_allowed_judge_host("not a url", env={})


def test_port_is_part_of_the_identity():
    # explicit port only matches an allowlist entry that carries the port
    assert is_allowed_judge_host(
        "http://gw.internal:8080/v1", env={"AEH_JUDGE_ALLOWED_HOSTS": "gw.internal:8080"}
    )
    assert not is_allowed_judge_host(
        "http://gw.internal:8080/v1", env={"AEH_JUDGE_ALLOWED_HOSTS": "gw.internal"}
    )
    assert judge_host("http://gw.internal:8080/v1") == "gw.internal:8080"
    assert judge_host("https://api.openai.com/v1") == "api.openai.com"


def test_disallowed_host_never_reaches_the_transport(monkeypatch):
    """A misconfigured base_url must degrade to rubric BEFORE any network call:
    the fallback note is recorded and urlopen is never invoked."""
    called = {"n": 0}

    def _refuse(req, timeout=None):  # pragma: no cover - must not happen
        called["n"] += 1
        raise AssertionError("egress guard must block the call before urlopen")

    monkeypatch.setattr(
        "agent_eval_harness.evaluators.llm_judge.judge.urllib.request.urlopen", _refuse
    )
    monkeypatch.setenv("OPENAI_API_KEY", "k")
    monkeypatch.delenv("AEH_JUDGE_ALLOWED_HOSTS", raising=False)
    judge = LiveJudge(api_key="k", base_url="https://evil.example.tld/v1", timeout_s=5)
    res = judge.evaluate(_c(), _o())
    assert called["n"] == 0
    assert res.meta["backend"] != "openai-compatible-live"
    assert "egress blocked" in res.meta["fallback"]
    assert "evil.example.tld" in res.meta["fallback"]


def test_allowed_host_proceeds_to_the_transport(monkeypatch):
    """With the host allowlisted (and a fake transport), the live path runs."""
    judge = LiveJudge(api_key="k", base_url="http://gw.internal/v1", timeout_s=5)
    monkeypatch.setenv("AEH_JUDGE_ALLOWED_HOSTS", "gw.internal")

    class _Resp:
        def read(self):
            return json.dumps(
                {
                    "choices": [
                        {
                            "message": {
                                "content": json.dumps(
                                    {
                                        "score": 0.9,
                                        "passed": True,
                                        "rationale": "ok",
                                        "confidence": 0.8,
                                    }
                                )
                            }
                        }
                    ]
                }
            ).encode()

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(
        "agent_eval_harness.evaluators.llm_judge.judge.urllib.request.urlopen",
        lambda req, timeout=None: _Resp(),
    )
    res = judge.evaluate(_c(), _o())
    assert res.meta["backend"] == "openai-compatible-live"
    assert res.meta["fallback"] is None
