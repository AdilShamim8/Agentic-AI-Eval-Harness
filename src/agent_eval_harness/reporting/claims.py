"""Evidence claims registry — machine-verified numbers the project says about itself.

The founding rule is "no fabricated results": every number must come from a
committed script or be labeled *Not measured yet*. The docs are the first
customer of that rule, and an interview is the harshest reader: a stale
number ("132 tests" long after the suite grew to 242) is a fabricated
result with a delay. ``agent-eval claims`` recomputes every self-describing
number live from the tree — dataset and benchmark counts, test-suite size,
incident and decision counts, gate wiring, baseline attribution — and
exits 1 when any claim no longer matches reality, so the docs (README,
evidence map, interview kit) get synced the same day they drift.

Design notes:

- Every checker is a *read-only* tree scan (bytes, YAML, TOML) except the
  test-count claim, which shells out to ``pytest --collect-only`` in the
  same interpreter class CI uses. No claim re-runs benchmarks; the suites
  already verify behavior — this module verifies *documentation*.
- Expected values are pinned here on purpose: when a count legitimately
  changes, the CI failure forces this registry AND the docs to move in the
  same commit. A claims file that derives expectations from the tree could
  never fail, and a check that cannot fail is not evidence.
- Paths are resolved from the repository root (walk up from this file, or
  ``$AEH_REPO_ROOT``); line counting is byte-level so CRLF checkouts count
  identically on every OS (INC-10's lesson applied to this tool too).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import yaml

GOLDEN_CASES_TOTAL = 320
GOLDEN_CASES_PER_PATTERN = 56
GOLDEN_PATTERNS = 6
BENCHMARKS_REGISTERED = 8
EVALUATORS_REGISTERED = 21
TESTS_COLLECTED = 392
INCIDENTS_DOCUMENTED = 12
DECISION_RECORDS = 20  # D-01..D-13 (13) + the 2026-10/11 series D11..D17 (7)
HAND_LABELS = 56
RUNTIME_DEPENDENCY = "PyYAML>=6.0.5"  # floor as currently pinned (claims tolerate floor-bumps)
PYTHON_FLOOR = ">=3.11"


@dataclass
class Claim:
    """One verifiable self-description: claim sentence + expected vs actual."""

    id: str
    claim: str
    expected: str
    actual: str
    ok: bool


def _repo_root() -> Path:
    """Repository root: $AEH_REPO_ROOT, else walk up from this file."""
    env = os.environ.get("AEH_REPO_ROOT")
    if env:
        return Path(env).resolve()
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "pyproject.toml").is_file() and (parent / "datasets").is_dir():
            return parent
    raise RuntimeError(
        f"repository root not found (no pyproject.toml + datasets/ above {here}); set AEH_REPO_ROOT"
    )


def _count_lines(path: Path) -> int:
    """Byte-level line count — identical on LF and CRLF checkouts."""
    data = path.read_bytes()
    if not data:
        return 0
    return data.count(b"\n") + (0 if data.endswith(b"\n") else 1)


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _pytest_collect_count(root: Path) -> str:
    """Collected test count via the same entry point CI uses.

    Non-quiet ``--collect-only``: its last line is ``N tests collected in
    X.XXs``. (Quiet mode prints per-file ``path: N`` lines with no summary
    — the parser would have to guess the format.)
    """
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "--collect-only"],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return f"pytest unavailable: {exc}"
    m = re.search(r"(\d+) tests? collected", proc.stdout + proc.stderr)
    if not m:
        tail = (proc.stdout + proc.stderr).strip().splitlines()[-1:]
        return f"unparsed output: {tail[0][:60] if tail else 'empty'}"
    return m.group(1)


def _check_golden_cases(root: Path) -> tuple[bool, str]:
    datasets = root / "datasets"
    if not datasets.is_dir():
        return False, "datasets/ missing"
    counts = []
    for golden in sorted(datasets.glob("*/golden.jsonl")):
        counts.append(_count_lines(golden))
    total = sum(counts)
    # 5 pattern suites of 56 + the independent 40-case ticketing suite
    pattern_counts = [c for c in counts if c == GOLDEN_CASES_PER_PATTERN]
    stateful_counts = [c for c in counts if c != GOLDEN_CASES_PER_PATTERN]
    ok = (
        len(pattern_counts) == 5
        and total == GOLDEN_CASES_TOTAL
        and len(counts) == GOLDEN_PATTERNS
        and sum(stateful_counts) == 40
    )
    return ok, (
        f"{len(counts)} dataset(s), {total} case(s)"
        f" (5 x {GOLDEN_CASES_PER_PATTERN} patterns + {sum(stateful_counts)} stateful)"
    )


def _check_benchmarks(root: Path) -> tuple[bool, str]:
    d = root / "benchmarks"
    if not d.is_dir():
        return False, "benchmarks/ missing"
    names = sorted(p.name for p in d.iterdir() if p.suffix in (".yaml", ".yml", ".json"))
    return len(names) == BENCHMARKS_REGISTERED, f"{len(names)} registered"


def _check_evaluators(_root: Path) -> tuple[bool, str]:
    from agent_eval_harness.evaluators import available_evaluators

    n = len(available_evaluators())
    return n == EVALUATORS_REGISTERED, f"{n} registered"


def _check_tests(root: Path, collect: bool) -> tuple[bool, str]:
    if not collect:
        return True, "skipped (fast mode)"
    if not (root / "tests").is_dir():
        return False, "tests/ missing"
    actual = _pytest_collect_count(root)
    return actual == str(TESTS_COLLECTED), actual


def _check_incidents(root: Path) -> tuple[bool, str]:
    path = root / "INCIDENTS.md"
    if not path.is_file():
        return False, "INCIDENTS.md missing"
    n = len(re.findall(r"^## INC-\d+", _read_text(path), re.M))
    return n == INCIDENTS_DOCUMENTED, f"{n} documented"


def _check_decisions(root: Path) -> tuple[bool, str]:
    path = root / "DECISIONS.md"
    if not path.is_file():
        return False, "DECISIONS.md missing"
    text = _read_text(path)
    adrs = len(re.findall(r"^## D-\d+", text, re.M))
    series = len(re.findall(r"^## D1[1-9] ", text, re.M))
    total = adrs + series
    return (total == DECISION_RECORDS), f"{total} records ({adrs} ADRs + {series} 2026-series)"


def _check_baseline(root: Path) -> tuple[bool, str]:
    path = root / "evals" / "baselines" / "main.json"
    if not path.is_file():
        return False, "evals/baselines/main.json missing"
    try:
        d: dict[str, Any] = _load_json(path)
    except ValueError as exc:
        return False, f"unreadable: {exc}"
    problems = []
    if not d.get("run_id"):
        problems.append("no run_id")
    if not d.get("author"):
        problems.append("no author attribution (M2)")
    if "metrics" not in d or "pass_rate" not in d.get("metrics", {}):
        problems.append("no metrics.pass_rate")
    return not problems, "ok" if not problems else "; ".join(problems)


def _load_json(path: Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    if not isinstance(d, dict):
        raise ValueError("not a JSON object")
    return d


def _check_hand_labels(root: Path) -> tuple[bool, str]:
    path = root / "evals" / "calibration" / "hand_labels.csv"
    if not path.is_file():
        return False, "evals/calibration/hand_labels.csv missing"
    lines = _read_text(path).strip().splitlines()
    rows = len(lines) - 1  # header
    return rows == HAND_LABELS, f"{rows} labeled"


def _check_pyproject(root: Path) -> tuple[bool, str]:
    path = root / "pyproject.toml"
    if not path.is_file():
        return False, "pyproject.toml missing"
    try:
        with open(path, "rb") as fh:
            d = tomllib.load(fh)
    except (tomllib.TOMLDecodeError, OSError) as exc:
        return False, f"unreadable: {exc}"
    deps = d.get("project", {}).get("dependencies", [])
    floor = d.get("project", {}).get("requires-python", "")
    problems = []
    # A single PyYAML runtime dependency with a *floor* (>=): the floor may be
    # bumped by dependabot without invalidating the claim (the 2026-12-21
    # 6.0.4->6.0.5 bump red-flagged the claims gate on three tests).
    if len(deps) != 1 or not re.fullmatch(r"PyYAML>=\d+\.\d+\.\d+", deps[0] or ""):
        problems.append(f"dependencies={deps}")
    if floor != PYTHON_FLOOR:
        problems.append(f"requires-python={floor!r}")
    return not problems, "ok" if not problems else "; ".join(problems)


def _check_packaging(root: Path) -> tuple[bool, str]:
    """Installability rules the metadata must satisfy (INC-12's guard).

    PEP 639: a string ``license`` is an SPDX *expression*, and SPDX
    expressions are mutually exclusive with ``License ::`` classifiers —
    setuptools rejects the metadata build, so ``pip install -e .`` fails
    outright. CI caught this after a metadata-only commit stayed green
    locally (no local step reinstalls the package). This check is pure
    TOML logic — version-independent, unlike setuptools itself — so it
    catches the conflict in seconds on every push.
    """
    path = root / "pyproject.toml"
    if not path.is_file():
        return False, "pyproject.toml missing"
    try:
        with open(path, "rb") as fh:
            d = tomllib.load(fh)
    except (tomllib.TOMLDecodeError, OSError) as exc:
        return False, f"unreadable: {exc}"
    project = d.get("project", {})
    problems: list[str] = []
    license_field = project.get("license")
    license_classifiers = [
        c for c in project.get("classifiers", []) if str(c).startswith("License ::")
    ]
    if isinstance(license_field, str) and license_field.strip() and license_classifiers:
        problems.append(
            f"SPDX license + license classifiers is invalid (PEP 639): {license_classifiers}"
        )
    if not project.get("urls"):
        problems.append("no [project.urls]")
    return not problems, "ok" if not problems else "; ".join(problems)


def _check_gates_fail_closed(root: Path) -> tuple[bool, str]:
    path = root / "configs" / "gates.yaml"
    if not path.is_file():
        return False, "configs/gates.yaml missing"
    try:
        d = yaml.safe_load(_read_text(path))
    except yaml.YAMLError as exc:
        return False, f"unreadable: {exc}"
    if not isinstance(d, dict):
        return False, "not a mapping"
    insufficient = d.get("pass_on_insufficient")
    minimum = (d.get("default") or {}).get("min_cases_for_gate")
    problems = []
    if insufficient is not False:
        problems.append(f"pass_on_insufficient={insufficient!r}")
    if minimum != 10:
        problems.append(f"default.min_cases_for_gate={minimum!r}")
    return not problems, "ok" if not problems else "; ".join(problems)


def _check_ci_wiring(root: Path) -> tuple[bool, str]:
    workflows = root / ".github" / "workflows"
    if not workflows.is_dir():
        return False, ".github/workflows/ missing"
    problems = []
    for name in ("ci.yml", "eval-gate.yml", "security.yml"):
        if not (workflows / name).is_file():
            problems.append(f"{name} missing")
    ci_text = _read_text(workflows / "ci.yml") if (workflows / "ci.yml").is_file() else ""
    for job in ("quality:", "raw-tree:", "docker-smoke:"):
        if job not in ci_text:
            problems.append(f"ci.yml lacks job {job.rstrip(':')}")
    gate_text = (
        _read_text(workflows / "eval-gate.yml") if (workflows / "eval-gate.yml").is_file() else ""
    )
    if "regression" not in gate_text:
        problems.append("eval-gate.yml does not run the regression gate")
    return not problems, "ok" if not problems else "; ".join(problems)


def _check_crlf_defense(root: Path) -> tuple[bool, str]:
    problems = []
    attrs = root / ".gitattributes"
    if not attrs.is_file() or "eol=lf" not in _read_text(attrs):
        problems.append(".gitattributes lacks eol=lf")
    hashing = root / "src" / "agent_eval_harness" / "registry" / "datasets.py"
    if not hashing.is_file() or b"\\r\\n" not in hashing.read_bytes():
        problems.append("dataset hashing lacks CRLF normalization (INC-10)")
    return not problems, "ok" if not problems else "; ".join(problems)


def _check_docker_modes(root: Path) -> tuple[bool, str]:
    path = root / "docker-compose.yml"
    if not path.is_file():
        return False, "docker-compose.yml missing"
    try:
        d = yaml.safe_load(_read_text(path))
    except yaml.YAMLError as exc:
        return False, f"unreadable: {exc}"
    services = list((d or {}).get("services", {}) or {})
    problems = []
    for svc in ("runner", "dashboard"):
        if svc not in services:
            problems.append(f"service '{svc}' missing")
    return not problems, "ok" if not problems else "; ".join(problems)


INTERVIEW_KIT = {  # the interview-selection stream's deliverables (docs/career/)
    "interview-narrative.md": 15,
    "positioning.md": 15,
    "evidence-map.md": 15,
    "star-stories.md": 40,
    "question-bank.md": 60,
    "deep-dive.md": 40,
}
ENGAGEMENT_RECORD = {  # the FDE engagement record (docs/fde/), all parts present
    "00-ENGAGEMENT-BRIEF.md": 10,
    "01-DISCOVERY-NOTES.md": 20,
    "02-REQUIREMENTS-SPEC.md": 20,
    "03-ACCEPTANCE-CRITERIA.md": 20,
    "90-SECOND-STORY.md": 40,
    "FDE-SYNTHESIS.md": 40,
    "WRITE-UP.md": 40,
}


def _check_min_sizes(base: Path, files: dict[str, int], label: str) -> tuple[bool, str]:
    """Every listed file exists with at least its minimum line count.

    The mins are floors, not exact counts: presence and substance, never
    frozen content (stories grow; the check grows with them).
    """
    problems = []
    for name, minimum in files.items():
        path = base / name
        if not path.is_file():
            problems.append(f"{name} missing")
            continue
        lines = _count_lines(path)
        if lines < minimum:
            problems.append(f"{name} {lines} < {minimum} lines")
    if not problems:
        return True, f"{len(files)} {label} files, substance-checked"
    return False, "; ".join(problems[:6])


def _check_interview_kit(root: Path) -> tuple[bool, str]:
    return _check_min_sizes(root / "docs" / "career", INTERVIEW_KIT, "kit")


def _check_engagement_record(root: Path) -> tuple[bool, str]:
    return _check_min_sizes(root / "docs" / "fde", ENGAGEMENT_RECORD, "record")


# Markdown links: [text](target) where target is not http(s)/mailto/#anchor
_MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)#\s]+)(?:#[^)\s]*)?\)")


def _check_doc_links(root: Path) -> tuple[bool, str]:
    """Relative file links in the handover docs must resolve.

    A broken link in an interview kit is a claim with no artifact — the
    exact failure mode this registry exists to catch. Scanned: README,
    QUICKSTART, and every docs/career + docs/fde markdown file. External
    http(s) links and pure anchors are out of scope (they are not repo
    artifacts).
    """
    scanned = 0
    broken: list[str] = []
    targets = [root / "README.md", root / "QUICKSTART.md"]
    targets += sorted((root / "docs" / "career").glob("*.md"))
    targets += sorted((root / "docs" / "fde").glob("*.md"))
    # submission package (final audit): its relative links must resolve too
    targets += sorted((root / "docs").glob("*.md"))
    pattern = _MD_LINK_RE
    for doc in targets:
        if not doc.is_file():
            broken.append(f"scan target missing: {doc.name}")
            continue
        scanned += 1
        for target in pattern.findall(_read_text(doc)):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            resolved = (doc.parent / target).resolve()
            try:
                resolved.relative_to(root.resolve())
            except ValueError:
                broken.append(f"{doc.name}: {target} escapes the repo")
                continue
            if not resolved.exists():
                broken.append(f"{doc.name}: {target}")
    if not broken:
        return True, f"{scanned} docs scanned, all relative links resolve"
    return False, "; ".join(broken[:6])


def build_claims_report(root: Path | None = None, *, collect: bool = True) -> dict[str, Any]:
    """Run every claim checker; returns a JSON-able report (exit code in summary)."""
    root = root or _repo_root()
    checks: list[tuple[str, str, str, bool, str]] = [
        (
            "golden_cases",
            f"{GOLDEN_CASES_TOTAL} golden cases: 5 patterns x {GOLDEN_CASES_PER_PATTERN} "
            "+ 40 stateful ticketing cases",
            f"{GOLDEN_CASES_TOTAL} cases / 5 x {GOLDEN_CASES_PER_PATTERN} + 40 ticketing",
            *_check_golden_cases(root),
        ),
        (
            "benchmarks",
            f"{BENCHMARKS_REGISTERED} benchmarks registered",
            str(BENCHMARKS_REGISTERED),
            *_check_benchmarks(root),
        ),
        (
            "evaluators",
            f"{EVALUATORS_REGISTERED} evaluators registered",
            str(EVALUATORS_REGISTERED),
            *_check_evaluators(root),
        ),
        (
            "tests",
            f"{TESTS_COLLECTED} tests collected in the full suite",
            str(TESTS_COLLECTED),
            *_check_tests(root, collect),
        ),
        (
            "incidents",
            f"{INCIDENTS_DOCUMENTED} incidents documented with what changed",
            str(INCIDENTS_DOCUMENTED),
            *_check_incidents(root),
        ),
        (
            "decisions",
            f"{DECISION_RECORDS} decision records (alternative, reason, cost)",
            f"{DECISION_RECORDS} (13 ADRs + 7 series)",
            *_check_decisions(root),
        ),
        (
            "baseline",
            "main baseline carries run_id + author attribution + metrics",
            "run_id + author + metrics",
            *_check_baseline(root),
        ),
        (
            "hand_labels",
            f"{HAND_LABELS} hand labels behind the judge calibration claim",
            str(HAND_LABELS),
            *_check_hand_labels(root),
        ),
        (
            "pyproject",
            f"single runtime dependency ({RUNTIME_DEPENDENCY}); Python {PYTHON_FLOOR}",
            f"deps=[{RUNTIME_DEPENDENCY}] / python {PYTHON_FLOOR}",
            *_check_pyproject(root),
        ),
        (
            "packaging_metadata",
            "packaging metadata is installable: SPDX license expression with no "
            "superseded License:: classifiers (PEP 639, INC-12); [project.urls] present",
            "SPDX license, 0 License:: classifiers, urls",
            *_check_packaging(root),
        ),
        (
            "gates_fail_closed",
            "gates fail closed: pass_on_insufficient=false, min 10 cases",
            "insufficient => FAIL",
            *_check_gates_fail_closed(root),
        ),
        (
            "ci_wiring",
            "CI wires quality + raw-tree + docker-smoke jobs and a blocking eval gate",
            "3 workflows, blocking gate",
            *_check_ci_wiring(root),
        ),
        (
            "crlf_defense",
            "dataset integrity is CRLF-proof (.gitattributes + byte normalization)",
            "eol=lf + normalized hashing",
            *_check_crlf_defense(root),
        ),
        (
            "docker_modes",
            "two deployment modes via compose (executor runner + read-only dashboard)",
            "runner + dashboard services",
            *_check_docker_modes(root),
        ),
        (
            "interview_kit",
            "the interview kit exists with substance (narrative, positioning, evidence map, "
            "STAR stories, question bank, deep-dive)",
            f"{len(INTERVIEW_KIT)} files, min sizes enforced",
            *_check_interview_kit(root),
        ),
        (
            "engagement_record",
            "the FDE engagement record is complete (brief → discovery → spec → bar → "
            "synthesis → write-up)",
            f"{len(ENGAGEMENT_RECORD)} files, min sizes enforced",
            *_check_engagement_record(root),
        ),
        (
            "doc_links",
            "every relative file link in README/QUICKSTART + career + fde docs resolves",
            "0 broken links",
            *_check_doc_links(root),
        ),
    ]
    claims = [
        Claim(
            id=cid,
            claim=sentence,
            expected=expected,
            actual=actual,
            ok=ok,
        )
        for cid, sentence, expected, ok, actual in checks
    ]
    verified = sum(1 for c in claims if c.ok)
    return {
        "claims": [asdict(c) for c in claims],
        "summary": {
            "verified": verified,
            "failed": len(claims) - verified,
            "total": len(claims),
        },
    }
