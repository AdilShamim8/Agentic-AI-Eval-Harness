"""Evidence claims registry (interview-selection stream) — tests.

Self-contained on purpose (INC-11's lesson): no ``tests.unit`` imports; the
fixture tree below is a minimal canonical repo that satisfies every claim,
and each failure-path test mutates exactly one thing.
"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from agent_eval_harness.reporting import claims as claims_mod
from agent_eval_harness.reporting.claims import (
    TESTS_COLLECTED,
    build_claims_report,
)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _fixture_repo(root: Path) -> None:
    for pattern in ("react", "plan_execute", "supervisor", "swarm", "map_reduce"):
        case = json.dumps({"id": "c1", "task": "do it"})
        _write(root / "datasets" / pattern / "golden.jsonl", (case + "\n") * 56)
    # the independent stateful ticketing suite (40 cases) completes the 320
    case = json.dumps({"id": "c1", "task": "open ticket"})
    _write(root / "datasets" / "ticketing" / "golden.jsonl", (case + "\n") * 40)
    for i in range(8):
        _write(root / "benchmarks" / f"b{i}.yaml", "name: bench\nversion: '1.0'\n")
    incidents = "\n".join(f"## INC-{n} title" for n in range(1, 13))
    _write(root / "INCIDENTS.md", f"# log\n\n{incidents}\n")
    decisions = (
        "\n".join(f"## D-{n:02d} title" for n in range(1, 14))
        + "\n"
        + "\n".join(f"## D1{n} title" for n in range(1, 8))
    )
    _write(root / "DECISIONS.md", f"# decisions\n\n{decisions}\n")
    _write(
        root / "evals" / "baselines" / "main.json",
        json.dumps(
            {
                "name": "main",
                "run_id": "abc123",
                "author": "alice",
                "metrics": {"pass_rate": 0.9, "cases": 56},
            }
        ),
    )
    rows = "\n".join(f"case-{n},1" for n in range(1, 57))
    _write(root / "evals" / "calibration" / "hand_labels.csv", f"case_id,label\n{rows}\n")
    _write(
        root / "pyproject.toml",
        '[project]\nname = "x"\nrequires-python = ">=3.11"\ndependencies = ["PyYAML>=6.0.4"]\n'
        'license = "MIT"\n\n[project.urls]\nHomepage = "https://example.com/x"\n',
    )
    _write(
        root / "configs" / "gates.yaml",
        "default:\n  min_cases_for_gate: 10\npass_on_insufficient: false\n",
    )
    _write(
        root / ".github" / "workflows" / "ci.yml",
        "jobs:\n  quality: {}\n  raw-tree: {}\n  docker-smoke: {}\n",
    )
    _write(
        root / ".github" / "workflows" / "eval-gate.yml",
        "steps:\n  - run: agent-eval regression RUN --baseline main\n",
    )
    _write(root / ".github" / "workflows" / "security.yml", "jobs: {}\n")
    _write(root / ".gitattributes", "* text=auto eol=lf\n")
    _write(
        root / "src" / "agent_eval_harness" / "registry" / "datasets.py",
        'def f(data):\n    return data.replace(b"\\r\\n", b"\\n")\n',
    )
    _write(
        root / "docker-compose.yml",
        yaml.safe_dump({"services": {"runner": {}, "dashboard": {}}}),
    )
    _write(root / "tests" / "test_x.py", "def test_x():\n    pass\n")
    # the interview kit + engagement record (docs claims)
    kit_sizes = {
        "interview-narrative.md": 15,
        "positioning.md": 15,
        "evidence-map.md": 15,
        "star-stories.md": 40,
        "question-bank.md": 60,
        "deep-dive.md": 40,
    }
    for name, n in kit_sizes.items():
        _write(root / "docs" / "career" / name, "".join(f"line {i}\n" for i in range(n)))
    record_sizes = {
        "00-ENGAGEMENT-BRIEF.md": 10,
        "01-DISCOVERY-NOTES.md": 20,
        "02-REQUIREMENTS-SPEC.md": 20,
        "03-ACCEPTANCE-CRITERIA.md": 20,
        "90-SECOND-STORY.md": 40,
        "FDE-SYNTHESIS.md": 40,
        "WRITE-UP.md": 40,
    }
    for name, n in record_sizes.items():
        _write(root / "docs" / "fde" / name, "".join(f"line {i}\n" for i in range(n)))
    _write(root / "README.md", "see [INCIDENTS](INCIDENTS.md)\n")
    _write(root / "QUICKSTART.md", "no links here\n")


def test_claims_all_verified_on_canonical_fixture(tmp_path):
    _fixture_repo(tmp_path)
    report = build_claims_report(tmp_path, collect=False)
    assert report["summary"]["failed"] == 0
    assert report["summary"]["total"] == 17
    assert all(c["ok"] for c in report["claims"])


def test_golden_case_drift_is_detected(tmp_path):
    _fixture_repo(tmp_path)
    gone = tmp_path / "datasets" / "swarm" / "golden.jsonl"
    gone.unlink()
    report = build_claims_report(tmp_path, collect=False)
    failed = {c["id"] for c in report["claims"] if not c["ok"]}
    assert failed == {"golden_cases"}


def test_incident_count_drift_is_detected(tmp_path):
    _fixture_repo(tmp_path)
    path = tmp_path / "INCIDENTS.md"
    _write(path, "# log\n\n" + "\n".join(f"## INC-{n} t" for n in range(1, 11)) + "\n")
    report = build_claims_report(tmp_path, collect=False)
    failed = {c["id"] for c in report["claims"] if not c["ok"]}
    assert failed == {"incidents"}


def test_gates_not_fail_closed_is_detected(tmp_path):
    _fixture_repo(tmp_path)
    path = tmp_path / "configs" / "gates.yaml"
    _write(path, "default:\n  min_cases_for_gate: 10\npass_on_insufficient: true\n")
    report = build_claims_report(tmp_path, collect=False)
    failed = {c["id"] for c in report["claims"] if not c["ok"]}
    assert failed == {"gates_fail_closed"}


def test_baseline_without_author_is_detected(tmp_path):
    _fixture_repo(tmp_path)
    path = tmp_path / "evals" / "baselines" / "main.json"
    d = json.loads(path.read_text(encoding="utf-8"))
    del d["author"]
    _write(path, json.dumps(d))
    report = build_claims_report(tmp_path, collect=False)
    failed = {c["id"] for c in report["claims"] if not c["ok"]}
    assert failed == {"baseline"}


def test_tests_claim_skipped_in_fast_mode(tmp_path):
    _fixture_repo(tmp_path)
    report = build_claims_report(tmp_path, collect=False)
    claim = next(c for c in report["claims"] if c["id"] == "tests")
    assert claim["ok"] and "skipped" in claim["actual"]


def test_broken_doc_link_is_detected(tmp_path):
    _fixture_repo(tmp_path)
    _write(
        tmp_path / "docs" / "career" / "star-stories.md",
        "".join(f"line {i}\n" for i in range(40)) + "see [the map](nope-does-not-exist.md)\n",
    )
    report = build_claims_report(tmp_path, collect=False)
    failed = {c["id"] for c in report["claims"] if not c["ok"]}
    assert failed == {"doc_links"}


def test_thin_kit_file_is_detected(tmp_path):
    _fixture_repo(tmp_path)
    _write(tmp_path / "docs" / "career" / "question-bank.md", "too thin\n")
    report = build_claims_report(tmp_path, collect=False)
    failed = {c["id"] for c in report["claims"] if not c["ok"]}
    assert failed == {"interview_kit"}


def test_missing_engagement_record_file_is_detected(tmp_path):
    _fixture_repo(tmp_path)
    (tmp_path / "docs" / "fde" / "WRITE-UP.md").unlink()
    report = build_claims_report(tmp_path, collect=False)
    failed = {c["id"] for c in report["claims"] if not c["ok"]}
    assert failed == {"engagement_record"}


def test_license_classifier_with_spdx_expression_is_detected(tmp_path):
    """INC-12 regression: a License:: classifier next to an SPDX license
    expression breaks `pip install -e .` (PEP 639) — the guard must catch it
    in seconds, not at install time."""
    _fixture_repo(tmp_path)
    _write(
        tmp_path / "pyproject.toml",
        '[project]\nname = "x"\nrequires-python = ">=3.11"\nlicense = "MIT"\n'
        'dependencies = ["PyYAML>=6.0.4"]\nclassifiers = ["License :: OSI Approved :: MIT License"]\n'
        '\n[project.urls]\nHomepage = "https://example.com/x"\n',
    )
    report = build_claims_report(tmp_path, collect=False)
    failed = {c["id"] for c in report["claims"] if not c["ok"]}
    assert failed == {"packaging_metadata"}


def test_missing_project_urls_is_detected(tmp_path):
    _fixture_repo(tmp_path)
    _write(
        tmp_path / "pyproject.toml",
        '[project]\nname = "x"\nrequires-python = ">=3.11"\nlicense = "MIT"\n'
        'dependencies = ["PyYAML>=6.0.4"]\n',
    )
    report = build_claims_report(tmp_path, collect=False)
    failed = {c["id"] for c in report["claims"] if not c["ok"]}
    assert failed == {"packaging_metadata"}


def test_tests_claim_uses_pytest_count(tmp_path, monkeypatch):
    _fixture_repo(tmp_path)
    monkeypatch.setattr(claims_mod, "_pytest_collect_count", lambda root: str(TESTS_COLLECTED))
    report = build_claims_report(tmp_path, collect=True)
    claim = next(c for c in report["claims"] if c["id"] == "tests")
    assert claim["ok"]
    monkeypatch.setattr(claims_mod, "_pytest_collect_count", lambda root: "999")
    report = build_claims_report(tmp_path, collect=True)
    claim = next(c for c in report["claims"] if c["id"] == "tests")
    assert not claim["ok"] and claim["actual"] == "999"


def test_claims_cli_exit_codes_follow_the_summary(tmp_path, monkeypatch, capsys):
    from agent_eval_harness.cli.app import main

    _fixture_repo(tmp_path)
    monkeypatch.setenv("AEH_REPO_ROOT", str(tmp_path))
    # --fast: the CLI test must not shell out to pytest on the fixture tree
    # (the fixture's 1-test suite would fail the 242-test claim by design).
    assert main(["claims", "--json", "--fast"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["summary"]["failed"] == 0
    path = tmp_path / "configs" / "gates.yaml"
    _write(path, "pass_on_insufficient: true\n")
    assert main(["claims", "--json", "--fast"]) == 1
