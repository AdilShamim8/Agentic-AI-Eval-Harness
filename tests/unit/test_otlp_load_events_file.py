"""OTLP: load_events_file skips blank lines, keeps order."""

from agent_eval_harness.observability.otlp import load_events_file


def test_load_skips_blanks(tmp_path):
    p = tmp_path / "r.events.jsonl"
    p.write_text('{"kind": "a"}\n\n{"kind": "b"}\n\n', encoding="utf-8")
    events = load_events_file(str(p))
    assert [e["kind"] for e in events] == ["a", "b"]
