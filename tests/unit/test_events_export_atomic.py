"""EventRecorder.export_jsonl: redacted, atomic, POSIX-normalized path."""

import json
import os

from agent_eval_harness.observability.events import EventRecorder


def test_export_redacts_and_counts(tmp_path):
    rec = EventRecorder("run-x")
    rec.emit("agent_step", {"note": "has sk-abcdefghijklmnop inside"}, case_id="c1")
    out = tmp_path / "events.jsonl"
    result = rec.export_jsonl(str(out))
    assert result["events"] == 1
    assert result["redactions"] >= 1
    text = out.read_text(encoding="utf-8")
    assert "sk-abcdefghijklmnop" not in text
    loaded = json.loads(text.splitlines()[0])
    assert loaded["case_id"] == "c1"
    assert not os.path.exists(str(out) + ".tmp")  # atomic: no temp left behind


def test_export_path_is_posix(tmp_path):
    rec = EventRecorder("run-p")
    rec.emit("e", {})
    result = rec.export_jsonl(str(tmp_path / "e.jsonl"))
    assert "\\" not in result["path"]
    assert "/" in result["path"]
