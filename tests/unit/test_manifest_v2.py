"""Manifest v2 reproducibility: one regeneration command reproduces the whole
tracked dataset state (incl. the ticketing suite + provenance) — INC-13-class
guard for the schema-v2 hand-edit found by the final audit."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def test_regenerated_manifest_matches_tracked(tmp_path: Path):
    out = tmp_path / "datasets"
    out.mkdir()
    # seed the ticketing suite into the regeneration tree (its own generator
    # owns it); generate_datasets must then emit a manifest covering it too
    ticketing = out / "ticketing"
    ticketing.mkdir()
    (ticketing / "golden.jsonl").write_bytes(
        (REPO / "datasets" / "ticketing" / "golden.jsonl").read_bytes()
    )

    rc = subprocess.run(
        [
            sys.executable,
            str(REPO / "scripts" / "generate_datasets.py"),
            "--out",
            str(out),
            "--no-verify",
        ],
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert rc.returncode == 0, rc.stderr[-400:]

    tracked = json.loads((REPO / "datasets" / "manifest.json").read_text(encoding="utf-8"))
    regen = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert regen == tracked, "regenerated manifest drifted from the tracked one:\n" + "\n".join(
        f"  {k}: regen={str(regen.get(k))[:80]} tracked={str(tracked.get(k))[:80]}"
        for k in sorted(set(regen) | set(tracked))
        if regen.get(k) != tracked.get(k)
    )


def test_tracked_manifest_is_schema_v2_with_provenance():
    tracked = json.loads((REPO / "datasets" / "manifest.json").read_text(encoding="utf-8"))
    assert tracked["manifest_schema_version"] == "2"
    assert set(tracked["provenance"]) == set(tracked["files"])
    for suite, prov in tracked["provenance"].items():
        assert prov["source"], suite
        assert prov["license"], suite
        assert prov["purpose"], suite
    assert tracked["totals"]["all"] == 320
    assert tracked["totals"]["ticketing"] == 40
