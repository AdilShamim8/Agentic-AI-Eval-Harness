"""agent-eval CLI — professional command surface (argparse + rich if available).

Exit codes: 0 ok · 1 gate/regression failure · 2 usage/infrastructure error.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

try:
    from rich.console import Console
    from rich.table import Table

    RICH = True
except ImportError:  # pragma: no cover
    RICH = False

from agent_eval_harness import __version__
from agent_eval_harness.comparison.compare import compare_runs
from agent_eval_harness.core.errors import InfraError
from agent_eval_harness.core.paths import default_baselines_dir, default_runs_dir
from agent_eval_harness.core.schemas import dumps
from agent_eval_harness.evaluators import available_evaluators
from agent_eval_harness.registry.datasets import (
    dataset_stats,
    validate_dataset,
)
from agent_eval_harness.registry.registry import list_benchmarks, load_benchmark
from agent_eval_harness.regression.engine import (
    check_regression,
    load_baseline,
)
from agent_eval_harness.reporting.reports import (
    build_json_report,
    build_markdown,
)
from agent_eval_harness.runner.experiments import (
    compute_calibration,
    export_calibration_sample,
    run_ablation,
    run_repro,
)
from agent_eval_harness.runner.runner import BenchmarkRunner, RunConfig, save_baseline

ERR = Console(stderr=True) if RICH else None
OUT = Console() if RICH else None

# Rich-markup stripper for the rich-less fallback (Python >= 3.11, PyYAML is
# the ONLY runtime dependency — the CLI must work identically without rich).
_MARKUP_RE = None


def _strip_markup(msg: str) -> str:
    global _MARKUP_RE
    import re

    if _MARKUP_RE is None:
        _MARKUP_RE = re.compile(r"\[/?[a-zA-Z #][^\]]*\]")
    return _MARKUP_RE.sub("", msg)


def _err(msg: str) -> None:
    """Print to stderr in rich OR plain mode (never assume rich is present)."""
    if ERR is not None:
        ERR.print(msg)
    else:
        sys.stderr.write(_strip_markup(msg) + "\n")


def _out(msg: str) -> None:
    if OUT is not None:
        OUT.print(msg)
    else:
        print(_strip_markup(msg))


def _print_table(title: str, headers: list[str], rows: list[list[str]]) -> None:
    if RICH:
        table = Table(title=title, header_style="bold cyan")
        for h in headers:
            table.add_column(h)
        for row in rows:
            table.add_row(*row)
        assert OUT is not None
        OUT.print(table)
    else:  # pragma: no cover
        print(f"== {title} ==")
        print(" | ".join(headers))
        for row in rows:
            print(" | ".join(row))


def _load_run(run_id: str, runs_dir: str | None = None):
    runs_dir = runs_dir or default_runs_dir()
    if os.path.isfile(run_id):
        path = run_id
    else:
        clean_id = run_id[:-5] if run_id.endswith(".json") else run_id
        path = os.path.join(runs_dir, f"{clean_id}.json")
    if not os.path.isfile(path):
        raise InfraError(f"run '{run_id}' not found at {path}")
    with open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    from agent_eval_harness.core.schemas import RunRecord, CaseVerdict
    from agent_eval_harness.core.errors import FailureClass

    verdicts = [
        CaseVerdict(
            case_id=v["case_id"],
            pattern=v.get("pattern", ""),
            category=v.get("category", ""),
            passed=v.get("passed", False),
            failure_class=FailureClass(v.get("failure_class", "none")),
            scores=v.get("scores", {}),
            failed_evaluators=v.get("failed_evaluators", []),
            evaluator_errors=v.get("evaluator_errors", []),
            final_answer=v.get("final_answer", ""),
            latency_ms=v.get("latency_ms", 0.0),
            tokens_in_est=v.get("tokens_in_est", 0),
            tokens_out_est=v.get("tokens_out_est", 0),
            tool_calls=v.get("tool_calls", 0),
            loop_detected=v.get("loop_detected", False),
            termination=v.get("termination", ""),
        )
        for v in d.get("verdicts", [])
    ]
    return RunRecord(
        run_id=d.get("run_id", ""),
        benchmark=d.get("benchmark", ""),
        benchmark_version=d.get("benchmark_version", ""),
        agent=d.get("agent", ""),
        agent_pattern=d.get("agent_pattern", ""),
        seed=d.get("seed", 0),
        ablation=d.get("ablation", "full"),
        versions=d.get("versions", {}),
        config=d.get("config", {}),
        verdicts=verdicts,
        metrics=d.get("metrics", {}),
        recorded_at=d.get("recorded_at", ""),
        events_path=d.get("events_path", ""),
        command=d.get("command", ""),
    )


# ---------------------------------------------------------------------------
# commands
# ---------------------------------------------------------------------------


def cmd_run(args) -> int:
    bm = load_benchmark(args.benchmark, args.registry)
    out_dir = args.out_dir or default_runs_dir()
    runner = BenchmarkRunner(
        bm,
        RunConfig(
            benchmark=args.benchmark,
            agent_spec=args.agent,
            seed=args.seed,
            ablation=args.ablation,
            skill=args.skill,
            limit=args.limit,
            out_dir=out_dir,
        ),
    )
    rec = runner.run()
    m = rec.metrics
    if args.json:
        print(dumps(rec))
    else:
        _print_table(
            f"Run {rec.run_id} — {rec.benchmark}",
            ["Metric", "Value"],
            [
                ["Pass rate", f"{m['passed']}/{m['cases']} = {m['pass_rate']:.1%}"],
                ["95% CI", f"[{m['pass_rate_ci95'][0]:.1%}, {m['pass_rate_ci95'][1]:.1%}]"],
                ["Runtime", f"{m['runtime_s']:.2f}s"],
                ["Loop rate", f"{m['behavior']['loop_rate']:.1%}"],
                ["Termination", f"{m['behavior']['termination_success']:.1%}"],
                ["Events", rec.events_path],
            ],
        )
        failed_gates = [g for g, s in m["threshold_gates"].items() if not s.get("passed")]
        if failed_gates and not args.limit:
            _err(f"[red]threshold gates FAILED: {', '.join(failed_gates)}[/red]")
            return 1
    if args.baseline:
        baselines_dir = getattr(args, "baselines", None) or default_baselines_dir()
        path = save_baseline(rec, args.baseline, out_dir=baselines_dir)
        print(f"baseline '{args.baseline}' saved -> {path}")
    return 0


def cmd_list(args) -> int:
    if args.what == "benchmarks":
        rows = [
            [b["name"], b["version"], b["pattern"], b["dataset"], b["description"]]
            for b in list_benchmarks(args.registry)
        ]
        _print_table("Benchmarks", ["Name", "Ver", "Pattern", "Dataset", "Description"], rows)
    elif args.what == "evaluators":
        _print_table("Evaluators", ["Name"], [[e] for e in available_evaluators()])
    elif args.what == "datasets":
        rows = []
        for pattern in ("react", "plan_execute", "supervisor", "swarm", "map_reduce"):
            path = f"datasets/{pattern}/golden.jsonl"
            if os.path.isfile(path):
                st = dataset_stats(path)
                rows.append(
                    [
                        pattern,
                        str(st["cases"]),
                        ", ".join(f"{k}:{v}" for k, v in sorted(st["by_category"].items())),
                        st["sha256"],
                    ]
                )
        _print_table("Datasets", ["Pattern", "Cases", "Categories", "sha256"], rows)
    return 0


def cmd_validate(args) -> int:
    issues: list[str] = []
    if args.dataset:
        issues = validate_dataset(args.dataset)
        target = args.dataset
    elif args.benchmark:
        bm = load_benchmark(args.benchmark, args.registry)
        issues = validate_dataset(_resolve_dataset(bm.dataset_path))
        target = args.benchmark
    else:  # all
        for b in list_benchmarks(args.registry):
            ds = _resolve_dataset(b["dataset"])
            issues += [f"{b['name']}: {i}" for i in validate_dataset(ds)]
        target = "all benchmarks"
    if issues:
        _err("[red]INVALID[/red]")
        for i in issues[:30]:
            _err(f"  - {i}")
        return 1
    print(f"VALID: {target}")
    return 0


def _resolve_dataset(path: str) -> str:
    for cand in (
        path,
        os.path.join("datasets", path),
        os.path.join("datasets", os.path.basename(path)),
    ):
        if os.path.isfile(cand):
            return cand
    return path


def cmd_baseline(args) -> int:
    """Baseline governance (roadmap M2): list / show / save / diff baselines."""
    from agent_eval_harness.regression.governance import diff_baselines, list_baselines

    baselines_dir = args.baselines or default_baselines_dir()
    if args.action == "list":
        rows = []
        for b in list_baselines(baselines_dir):
            if "error" in b:
                rows.append([b["name"], "ERROR", "", "", "", b["error"]])
                continue
            rate = b["pass_rate"]
            rows.append(
                [
                    b["name"],
                    b["benchmark"],
                    b["run_id"][:12],
                    b["author"],
                    str(b["cases"] if b["cases"] is not None else "?"),
                    f"{rate:.1%}" if rate is not None else "?",
                    b["created_at"][:10],
                ]
            )
        _print_table(
            "Baselines",
            ["Name", "Benchmark", "Run", "Author", "Cases", "Pass rate", "Created"],
            rows,
        )
        if not rows:
            _err(f"[yellow]no baselines found in {baselines_dir}[/yellow]")
        return 0
    if args.action == "show":
        base = load_baseline(args.name, baselines_dir=baselines_dir)
        print(dumps(base))
        return 0
    if args.action == "save":
        rec = _load_run(args.run, args.runs or default_runs_dir())
        author = args.author or os.environ.get("AEH_BASELINE_AUTHOR", "")
        if not author:
            _err(
                "[yellow]no author recorded: pass --author or set AEH_BASELINE_AUTHOR "
                "(the baseline will carry an empty attribution)[/yellow]"
            )
        path = save_baseline(
            rec, args.name, notes=args.notes or "", out_dir=baselines_dir, author=author
        )
        print(
            f"baseline '{args.name}' saved -> {path} "
            f"(run {rec.run_id}, author: {author or 'unattributed'})"
        )
        return 0
    # diff
    ba = load_baseline(args.baseline_a, baselines_dir=baselines_dir)
    bb = load_baseline(args.baseline_b, baselines_dir=baselines_dir)
    d = diff_baselines(ba, bb)
    if args.json:
        print(json.dumps(d, indent=2, sort_keys=True, default=str))
        return 0
    ov = d["overall"]
    rows = [
        [
            "overall pass rate",
            f"{ov['a_pass_rate']:.1%}" if ov["a_pass_rate"] is not None else "?",
            f"{ov['b_pass_rate']:.1%}" if ov["b_pass_rate"] is not None else "?",
            f"{ov['delta']:+.3f}" if ov["delta"] is not None else "?",
        ]
    ] + [
        [f"eval:{e['evaluator']}", f"{e['a']:.3f}", f"{e['b']:.3f}", f"{e['delta']:+.3f}"]
        for e in d["per_evaluator"]
    ]
    _print_table(f"Baseline diff: {ba.name} -> {bb.name}", ["Metric", "A", "B", "Delta"], rows)
    if not d["comparable"]:
        _err("[red]NOT COMPARABLE — do not read this diff as a quality change:[/red]")
        for p in d["compatibility_problems"]:
            _err(f"  - {p}")
        return 1
    return 0


def cmd_lineage(args) -> int:
    """Experiment lineage index (roadmap M3): runs ↔ baselines ↔ comparability."""
    from agent_eval_harness.regression.lineage import build_lineage_index

    idx = build_lineage_index(
        args.runs or default_runs_dir(), args.baselines or default_baselines_dir()
    )
    if args.json:
        print(json.dumps(idx, indent=2, sort_keys=True, default=str))
        return 0
    rows = []
    for link in idx["links"]:
        comparable = link["comparable_run_ids"]
        rows.append(
            [
                link["baseline"],
                link["benchmark"],
                link["baseline_run_id"][:12],
                link["author"] or "(unattributed)",
                str(len(comparable)),
                ", ".join(c[:12] for c in comparable[-3:]) or "-",
            ]
        )
    _print_table(
        "Lineage: baselines ↔ comparable runs",
        ["Baseline", "Benchmark", "Run", "Author", "Comparable", "Latest 3"],
        rows,
    )
    n_runs = len(idx["runs"])
    orphans = idx["orphan_run_ids"]
    _out(
        f"{n_runs} run record(s), {len(idx['links'])} baseline link(s), "
        f"{len(orphans)} orphan run(s) (no comparable baseline)"
    )
    if orphans:
        _err(
            "[yellow]orphan runs — evidence nobody gates against: "
            + ", ".join(o[:12] for o in orphans[:8])
            + ("…" if len(orphans) > 8 else "")
            + "[/yellow]"
        )
    corrupt = [r for r in idx["runs"] if "error" in r] + [
        b for b in idx["baselines"] if "error" in b
    ]
    for c in corrupt:
        _err(f"[red]unreadable: {c.get('run_id') or c.get('name')}: {c['error']}[/red]")
    if getattr(args, "fail_on_orphans", False) and orphans:
        _err(
            f"[red]{len(orphans)} orphan run(s) exist — evidence nobody gates "
            "against; refusing (exit 1)[/red]"
        )
        return 1
    return 0


def cmd_claims(args) -> int:
    """Evidence claims (interview-selection stream): verify every number the
    docs say about the repo, live, and fail loudly on drift."""
    from agent_eval_harness.reporting.claims import build_claims_report

    try:
        report = build_claims_report(collect=not args.fast)
    except RuntimeError as exc:
        _err(f"[red]claims: {exc}[/red]")
        return 2
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0 if report["summary"]["failed"] == 0 else 1
    rows = [
        [
            "VERIFIED" if c["ok"] else "FAILED",
            c["id"],
            c["claim"],
            c["expected"],
            c["actual"],
        ]
        for c in report["claims"]
    ]
    _print_table(
        "Evidence claims: docs vs tree",
        ["Status", "Claim", "What the docs say", "Expected", "Actual"],
        rows,
    )
    s = report["summary"]
    _out(
        f"{s['verified']}/{s['total']} claims verified, {s['failed']} failed"
        + (
            " — sync the docs (README, evidence map, interview kit) and the"
            " registry constants in the same commit"
            if s["failed"]
            else ""
        )
    )
    return 0 if s["failed"] == 0 else 1


def cmd_otlp(args) -> int:
    """OTLP export (roadmap M7): run events -> OTLP/HTTP JSON spans."""
    from agent_eval_harness.observability.otlp import (
        OtlpExporter,
        events_to_otlp,
        load_events_file,
    )

    runs_dir = args.runs or default_runs_dir()
    clean_id = args.run_id[:-5] if args.run_id.endswith(".json") else args.run_id
    events_path = os.path.join(runs_dir, f"{clean_id}.events.jsonl")
    if not os.path.isfile(events_path):
        _err(f"[red]events log not found at {events_path}[/red]")
        return 2
    events = load_events_file(events_path)
    if args.dry_run:
        print(json.dumps(events_to_otlp(events, clean_id), indent=2, sort_keys=True))
        _out(f"{len(events)} event(s) converted (dry run; nothing sent)")
        return 0
    exporter = OtlpExporter(args.endpoint, timeout=args.timeout)
    result = exporter.export(events, clean_id)
    if result["ok"]:
        _out(
            f"{result['spans']} span(s) exported to {result['endpoint']} "
            f"(HTTP {result['http_status']})"
        )
        return 0
    _err(
        f"[red]OTLP export failed: {result['error']} "
        f"(spans: {result['spans']}, endpoint: {result['endpoint']})[/red]"
    )
    return 1


def cmd_compare(args) -> int:
    a = _load_run(args.run_a, args.runs or default_runs_dir())
    b = _load_run(args.run_b, args.runs or default_runs_dir())
    comp = compare_runs(a, b)
    if args.json:
        print(dumps(comp))
        return 0
    _print_table(
        f"{a.benchmark}: {comp.run_a} vs {comp.run_b}",
        ["Metric", "A", "B", "Delta"],
        [
            [
                "Pass rate",
                f"{comp.pass_rate_a:.1%}",
                f"{comp.pass_rate_b:.1%}",
                f"{comp.delta:+.3f}",
            ],
            ["McNemar p", str(comp.mcnemar["p_value"]), "", ""],
            [
                "Bootstrap Δ 95% CI",
                f"[{comp.bootstrap_delta['ci_low']:+.3f}, {comp.bootstrap_delta['ci_high']:+.3f}]",
                "",
                f"{comp.bootstrap_delta['repeats']} resamples",
            ],
            [
                "Flips P→F",
                str(len(comp.flips_pass_to_fail)),
                "; ".join(comp.flips_pass_to_fail[:6]),
                "",
            ],
            ["Flips F→P", str(len(comp.flips_fail_to_pass)), "", ""],
        ]
        + [
            [f"eval:{ev}", f"{s['mean_a']:.3f}", f"{s['mean_b']:.3f}", f"{s['delta']:+.3f}"]
            for ev, s in comp.per_evaluator.items()
        ],
    )
    for w in comp.version_warnings:
        _err(f"[yellow]version drift: {w}[/yellow]")
    return 0


def cmd_report(args) -> int:
    rec = _load_run(args.run_id, args.runs or default_runs_dir())
    comparison = gate = None
    if args.compare:
        comparison = compare_runs(_load_run(args.compare, args.runs or default_runs_dir()), rec)
    if args.baseline:
        gate = check_regression(
            rec, load_baseline(args.baseline, args.baselines or default_baselines_dir())
        )
    if args.format == "json":
        text = build_json_report(rec, comparison, gate)
    else:
        text = build_markdown(rec, comparison, gate)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"report written -> {args.out}")
    else:
        print(text)
    return 0


def cmd_regression(args) -> int:
    rec = _load_run(args.run_id, args.runs or default_runs_dir())
    base = load_baseline(args.baseline, args.baselines or default_baselines_dir())
    gate = check_regression(rec, base, args.gates)
    if args.json:
        print(dumps(gate))
    else:
        verdict = "GATE PASS" if gate.passed else "GATE FAIL"
        _print_table(
            f"Regression gate vs '{base.name}' ({rec.benchmark})",
            ["Metric", "Baseline", "New", "Delta", "Threshold", "Verdict"],
            [
                [
                    f.metric,
                    f"{f.baseline:.3f}",
                    f"{f.new:.3f}",
                    f"{f.delta:+.3f}",
                    f"{f.threshold:+.3f}",
                    f.verdict,
                ]
                for f in gate.findings
            ],
        )
        print(f"{verdict}: {gate.summary}")
    return gate.exit_code


def cmd_ablate(args) -> int:
    result = run_ablation(
        args.benchmark,
        args.profiles.split(",") if args.profiles else None,
        skill=args.skill,
        seed=args.seed,
    )
    if args.json:
        print(json.dumps(result, indent=2))
        return 0
    rows = [
        [
            p,
            f"{r['pass_rate']:.1%}",
            f"{r['recovery_rate']:.0%}" if r["recovery_rate"] is not None else "n/a",
            f"{r['tool_efficiency']:.2f}" if r["tool_efficiency"] is not None else "n/a",
            f"{r['loop_rate']:.1%}",
        ]
        for p, r in result["profiles"].items()
    ]
    _print_table(
        f"Ablation study — {args.benchmark}",
        ["Profile", "Pass rate", "Recovery", "Efficiency", "Loop rate"],
        rows,
    )
    for p, a in result["attribution"].items():
        print(f"  {p}: pass-rate delta {a['pass_rate_delta']:+.3f}")
    return 0


def cmd_calibrate(args) -> int:
    if args.labels:
        result = compute_calibration(args.labels)
    else:
        result = export_calibration_sample(
            args.benchmark, sample_n=args.sample, seed=args.seed, skill=args.skill
        )
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for k, v in result.items():
            print(f"  {k}: {v}")
    if "cohens_kappa" in result and not result["kappa_met"]:
        return 1
    return 0


def cmd_repro(args) -> int:
    result = run_repro(
        args.benchmark,
        repeats=args.repeats,
        seed=args.seed,
        vary_seed=args.vary_seed,
        skill=args.skill,
    )
    if args.json:
        print(json.dumps(result, indent=2))
        return 0
    _print_table(
        f"Reproducibility — {args.benchmark}",
        ["Run", "Pass rate"],
        [[str(i + 1), f"{r:.1%}"] for i, r in enumerate(result["pass_rates"])],
    )
    print(
        f"  max spread: {result['max_spread_pp']}pp "
        f"(target <= {result['target_within_pp']}pp: "
        f"{'MET' if result['target_met'] else 'MISSED'})"
    )
    print(f"  semantically identical (same seed): {result['byte_identical_same_seed']}")
    return 0 if result["target_met"] else 1


def cmd_info(args) -> int:
    runs_dir = getattr(args, "runs", None) or default_runs_dir()
    rec = _load_run(args.run_id, runs_dir)
    print(
        dumps(
            {k: v for k, v in rec.__dict__.items() if k != "verdicts"}
            if hasattr(rec, "__dict__")
            else rec
        )
    )
    m = rec.metrics
    print(
        f"verdicts: {len(rec.verdicts)} | failures: {sum(1 for v in rec.verdicts if not v.passed)}"
    )
    return 0


# ---------------------------------------------------------------------------
# analyze / promote — systematic error analysis (brief §10, backlog B-08)
# ---------------------------------------------------------------------------


def cmd_analyze(args) -> int:
    """Import a sanitized run artifact and surface representative failures."""
    from agent_eval_harness.analysis.traces import (
        case_summaries_from_run,
        select_representative,
    )
    from agent_eval_harness.analysis.taxonomy import TAXONOMY_VERSION, dimensions_documentation

    runs_dir = getattr(args, "runs", None) or default_runs_dir()
    rec = _load_run(args.run_id, runs_dir)
    payload = json.loads(dumps({k: v for k, v in rec.__dict__.items()}) or "{}")
    summaries = case_summaries_from_run(payload)
    failures = [s for s in summaries if not s.passed]
    picked = select_representative(summaries, per_shape=args.per_shape)
    out = {
        "run_id": payload.get("run_id", args.run_id),
        "cases": len(summaries),
        "failures": len(failures),
        "representative_failures": [
            {
                "case_id": s.case_id,
                "failure_class": s.failure_class,
                "failed_evaluators": s.failed_evaluators,
                "final_answer": s.final_answer[:120],
            }
            for s in picked
        ],
        "taxonomy_version": TAXONOMY_VERSION,
        "dimensions": dimensions_documentation(),
    }
    if getattr(args, "json", False):
        print(dumps(out))
    else:
        print(f"run {out['run_id']}: {out['failures']}/{out['cases']} failures")
        for s in picked:
            print(
                f"  - {s.case_id} [{s.failure_class}] "
                f"failed evaluators: {', '.join(s.failed_evaluators) or '(none)'}"
            )
        print(f"taxonomy dimensions: {len(out['dimensions'])} (version {out['taxonomy_version']})")
    return 0


def cmd_promote(args) -> int:
    """Emit a regression-case candidate patch for one labeled failing case."""
    from agent_eval_harness.analysis.labels import load_labels, promote_to_regression_case
    from agent_eval_harness.analysis.traces import case_summaries_from_run

    runs_dir = getattr(args, "runs", None) or default_runs_dir()
    rec = _load_run(args.run_id, runs_dir)
    payload = json.loads(dumps({k: v for k, v in rec.__dict__.items()}) or "{}")
    labels = load_labels(args.labels)
    summaries = case_summaries_from_run(payload)
    target = [s for s in summaries if s.case_id == args.case_id]
    if not target:
        raise InfraError(f"case '{args.case_id}' not found in run {args.run_id}")
    patch = promote_to_regression_case(target[0], labels)
    print(dumps(patch))
    return 0


# ---------------------------------------------------------------------------
# status — operator one-glance health view (FDE handover: what ops checks)
# ---------------------------------------------------------------------------


def _scan_runs(runs_dir: str) -> dict[str, dict]:
    """Lightweight scan of run records: latest run per benchmark."""
    latest: dict[str, dict] = {}
    if not os.path.isdir(runs_dir):
        return latest
    for fname in os.listdir(runs_dir):
        if not fname.endswith(".json"):
            continue
        try:
            with open(os.path.join(runs_dir, fname), encoding="utf-8") as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            continue
        bm = d.get("benchmark")
        if not bm:
            continue
        ts = d.get("recorded_at", "")
        if bm not in latest or ts > latest[bm].get("recorded_at", ""):
            latest[bm] = {
                "run_id": d.get("run_id", fname[:-5]),
                "recorded_at": ts,
                "pass_rate": d.get("metrics", {}).get("pass_rate"),
                "cases": d.get("metrics", {}).get("cases"),
                "agent": d.get("agent", ""),
                "skill": d.get("config", {}).get("skill"),
            }
    return latest


def cmd_status(args) -> int:
    runs = _scan_runs(args.runs or default_runs_dir())
    baselines: dict[str, dict] = {}
    if os.path.isdir(args.baselines or default_baselines_dir()):
        for fname in os.listdir(args.baselines):
            if not fname.endswith(".json"):
                continue
            try:
                with open(os.path.join(args.baselines, fname), encoding="utf-8") as fh:
                    b = json.load(fh)
            except (OSError, ValueError):
                continue
            baselines[fname[:-5]] = b

    base_name = args.baseline or "main"
    base = baselines.get(base_name)
    if base is None and not os.path.isdir(args.baselines or default_baselines_dir()):
        pass  # baselines listing already tolerant
    bm_names = set(runs)
    try:
        bm_names |= {b["name"] for b in list_benchmarks(None)}
    except Exception:  # registry unavailable — fall back to runs only
        pass

    rows: list[list[str]] = []
    degraded: list[str] = []
    for bm in sorted(bm_names):
        r = runs.get(bm)
        base_pr = (
            base.get("metrics", {}).get("pass_rate")
            if base and bm == base.get("benchmark")
            else None
        )
        if r is None:
            rows.append([bm, "—", "—", "—", "no runs yet"])
            continue
        pr = r["pass_rate"]
        delta = "—"
        verdict = "ok"
        if base_pr is not None and pr is not None:
            dpp = (pr - base_pr) * 100
            delta = f"{dpp:+.1f}pp"
            if dpp <= -3.0:
                verdict = "REGRESSION"
                degraded.append(bm)
            elif dpp <= -1.0:
                verdict = "watch"
        rows.append([bm, r["run_id"][:12], f"{pr:.1%}" if pr is not None else "—", delta, verdict])

    _print_table(
        "agent-eval status — latest run per benchmark"
        + (f" vs baseline '{base_name}'" if base else ""),
        ["Benchmark", "Latest run", "Pass rate", "vs baseline", "Verdict"],
        rows,
    )

    # dataset health (hash-verified golden sets)
    ds_rows = []
    for pattern in ("react", "plan_execute", "supervisor", "swarm", "map_reduce"):
        path = f"datasets/{pattern}/golden.jsonl"
        if os.path.isfile(path):
            st = dataset_stats(path)
            ds_rows.append([pattern, str(st["cases"]), st["sha256"]])
    if ds_rows:
        _print_table(
            "Golden datasets (sha256-verified)", ["Pattern", "Cases", "sha256[:16]"], ds_rows
        )

    # judge calibration state, if experiments have been run
    cal_note = "not measured yet (run: agent-eval calibrate)"
    exp_path = "evals/results/experiments.json"
    if os.path.isfile(exp_path):
        try:
            with open(exp_path, encoding="utf-8") as fh:
                exp = json.load(fh)
            cal = exp.get("calibration", {})
            if cal.get("cohens_kappa") is not None:
                cal_note = (
                    f"kappa {cal['cohens_kappa']:.3f} "
                    f"(n={cal.get('n')}, target >= {cal.get('kappa_target')})"
                )
        except (OSError, ValueError):
            pass
    print(f"judge calibration: {cal_note}")
    if degraded:
        _err(
            f"[red]REGRESSION in: {', '.join(degraded)} — "
            "run `agent-eval regression <run_id> --baseline main` for the gate[/red]"
        )
        return 1
    print("handover: see RUNBOOK.md (operations) · docs/fde/ (engagement record)")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    from agent_eval_harness.web.server import run_server

    run_server(host=args.host, port=args.port, runs_dir=args.runs, baselines_dir=args.baselines)
    return 0


# ---------------------------------------------------------------------------
# parser
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="agent-eval",
        description="pytest for Agentic AI — evaluation harness & benchmark runner",
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="run a benchmark")
    run.add_argument("--benchmark", required=True)
    run.add_argument("--agent", default="")
    run.add_argument("--seed", type=int, default=20260912)
    run.add_argument("--skill", type=float, default=0.85)
    run.add_argument("--ablation", default=None, help="override benchmark ablation profile")
    run.add_argument("--limit", type=int, default=None)
    run.add_argument(
        "--out",
        dest="out_dir",
        default=None,
        help="runs directory (default: $AEH_RUNS_DIR or evals/runs)",
    )
    run.add_argument("--registry", default=None)
    run.add_argument("--baseline", default=None, help="save run as named baseline")
    run.add_argument(
        "--baselines",
        default=None,
        help="output directory for saved baselines (default: $AEH_BASELINES_DIR or evals/baselines)",
    )
    run.add_argument("--json", action="store_true")
    run.set_defaults(func=cmd_run)

    ls = sub.add_parser("list", help="list benchmarks|evaluators|datasets")
    ls.add_argument("what", choices=["benchmarks", "evaluators", "datasets"])
    ls.add_argument("--registry", default=None)
    ls.set_defaults(func=cmd_list)

    val = sub.add_parser("validate", help="validate datasets & benchmarks")
    val.add_argument("--dataset", default=None)
    val.add_argument("--benchmark", default=None)
    val.add_argument("--registry", default=None)
    val.set_defaults(func=cmd_validate)

    cmp_ = sub.add_parser("compare", help="compare two runs")
    cmp_.add_argument("run_a")
    cmp_.add_argument("run_b")
    cmp_.add_argument("--runs", default=None)
    cmp_.add_argument("--json", action="store_true")
    cmp_.set_defaults(func=cmd_compare)

    rep = sub.add_parser("report", help="generate a run report")
    rep.add_argument("run_id")
    rep.add_argument("--format", choices=["md", "json"], default="md")
    rep.add_argument("--out", default=None)
    rep.add_argument("--compare", default=None, help="baseline run id for comparison")
    rep.add_argument("--baseline", default=None, help="named baseline for gate section")
    rep.add_argument("--baselines", default=None)
    rep.add_argument("--runs", default=None)
    rep.set_defaults(func=cmd_report)

    reg = sub.add_parser("regression", help="check a run against a baseline gate")
    reg.add_argument("run_id")
    reg.add_argument("--baseline", required=True)
    reg.add_argument("--baselines", default=None)
    reg.add_argument("--runs", default=None)
    reg.add_argument("--gates", default=None)
    reg.add_argument("--json", action="store_true")
    reg.set_defaults(func=cmd_regression)

    base = sub.add_parser(
        "baseline", help="baseline governance: list / show / save / diff (roadmap M2)"
    )
    base_sub = base.add_subparsers(dest="action", required=True)
    b_ls = base_sub.add_parser("list", help="list baselines with identity + attribution")
    b_ls.add_argument("--baselines", default=None)
    b_sh = base_sub.add_parser("show", help="print one baseline record as JSON")
    b_sh.add_argument("name")
    b_sh.add_argument("--baselines", default=None)
    b_sv = base_sub.add_parser("save", help="promote a run to a named baseline")
    b_sv.add_argument("name")
    b_sv.add_argument("--run", required=True, help="run id (or record path) to promote")
    b_sv.add_argument("--notes", default=None)
    b_sv.add_argument(
        "--author",
        default=None,
        help="who approves this baseline (default: $AEH_BASELINE_AUTHOR)",
    )
    b_sv.add_argument("--runs", default=None)
    b_sv.add_argument("--baselines", default=None)
    b_df = base_sub.add_parser("diff", help="structured, compatibility-checked baseline diff")
    b_df.add_argument("baseline_a")
    b_df.add_argument("baseline_b")
    b_df.add_argument("--baselines", default=None)
    b_df.add_argument("--json", action="store_true")
    base.set_defaults(func=cmd_baseline)

    lin = sub.add_parser(
        "lineage",
        help="queryable index: runs ↔ baselines ↔ comparability links (roadmap M3)",
    )
    lin.add_argument("--runs", default=None)
    lin.add_argument("--baselines", default=None)
    lin.add_argument("--json", action="store_true")
    lin.add_argument(
        "--fail-on-orphans",
        action="store_true",
        help="exit 1 when orphan runs exist (evidence nobody gates against)",
    )
    lin.set_defaults(func=cmd_lineage)

    claims = sub.add_parser(
        "claims",
        help="verify every number the docs claim about this repo (exit 1 on drift)",
    )
    claims.add_argument("--json", action="store_true")
    claims.add_argument(
        "--fast",
        action="store_true",
        help="skip the pytest collection claim (counts only; docs still verified)",
    )
    claims.set_defaults(func=cmd_claims)

    otlp = sub.add_parser(
        "otlp",
        help="export a run's events as OTLP/HTTP JSON spans (roadmap M7)",
    )
    otlp.add_argument("run_id")
    otlp.add_argument(
        "--endpoint",
        default="http://localhost:4318/v1/traces",
        help="OTLP/HTTP receiver endpoint",
    )
    otlp.add_argument("--timeout", type=float, default=5.0)
    otlp.add_argument("--dry-run", action="store_true", help="print spans, send nothing")
    otlp.add_argument("--runs", default=None, help="path to runs directory")
    otlp.set_defaults(func=cmd_otlp)

    abl = sub.add_parser("ablate", help="harness ablation study")
    abl.add_argument("--benchmark", required=True)
    abl.add_argument("--profiles", default=None, help="comma-separated profile list")
    abl.add_argument("--skill", type=float, default=0.85)
    abl.add_argument("--seed", type=int, default=20260912)
    abl.add_argument("--json", action="store_true")
    abl.set_defaults(func=cmd_ablate)

    cal = sub.add_parser("calibrate", help="judge calibration vs human labels")
    cal.add_argument("--benchmark", default="react_basic")
    cal.add_argument("--sample", type=int, default=60)
    cal.add_argument("--seed", type=int, default=20260912)
    cal.add_argument("--skill", type=float, default=0.85)
    cal.add_argument("--labels", default=None, help="filled hand-label CSV")
    cal.add_argument("--json", action="store_true")
    cal.set_defaults(func=cmd_calibrate)

    repro = sub.add_parser("repro", help="reproducibility repeats")
    repro.add_argument("--benchmark", required=True)
    repro.add_argument("--repeats", type=int, default=5)
    repro.add_argument("--seed", type=int, default=20260912)
    repro.add_argument("--vary-seed", action="store_true")
    repro.add_argument("--skill", type=float, default=0.85)
    repro.add_argument("--json", action="store_true")
    repro.set_defaults(func=cmd_repro)

    info = sub.add_parser("info", help="run metadata")
    info.add_argument("run_id")
    info.add_argument("--runs", default=None, help="path to runs directory")
    info.set_defaults(func=cmd_info)

    ana = sub.add_parser(
        "analyze",
        help="systematic error analysis: representative failures of a run (brief §10)",
    )
    ana.add_argument("run_id")
    ana.add_argument(
        "--runs", default=None, help="path to runs directory (default: evals/runs)"
    )
    ana.add_argument(
        "--per-shape",
        type=int,
        default=3,
        help="max examples per distinct failure shape (default: 3)",
    )
    ana.add_argument("--json", action="store_true", help="machine-readable output")
    ana.set_defaults(func=cmd_analyze)

    pro = sub.add_parser(
        "promote",
        help="emit a regression-case candidate patch for one labeled failing case",
    )
    pro.add_argument("run_id")
    pro.add_argument("case_id")
    pro.add_argument("--labels", required=True, help="path to the label store JSON")
    pro.add_argument("--runs", default=None, help="path to runs directory")
    pro.set_defaults(func=cmd_promote)

    status = sub.add_parser(
        "status", help="operator health view: latest runs vs baseline, datasets, judge"
    )
    status.add_argument("--runs", default=None)
    status.add_argument("--baselines", default=None)
    status.add_argument(
        "--baseline", default=None, help="baseline name to compare against (default: main)"
    )
    status.set_defaults(func=cmd_status)

    srv = sub.add_parser("serve", help="launch interactive web dashboard and API server")
    srv.add_argument("--host", default="127.0.0.1", help="host address (default: 127.0.0.1)")
    srv.add_argument("--port", type=int, default=8000, help="port number (default: 8000)")
    srv.add_argument("--runs", default=None, help="path to runs directory")
    srv.add_argument("--baselines", default=None, help="path to baselines directory")
    srv.set_defaults(func=cmd_serve)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except KeyboardInterrupt:
        _err("\n[yellow]Interrupted by user.[/yellow]")
        return 130
    except InfraError as exc:
        _err(f"[red]error:[/red] {exc}")
        return 2
    except FileNotFoundError as exc:
        _err(f"[red]error:[/red] {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
