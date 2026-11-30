"""OTLP: span/trace ids derive from event content — same input, same ids."""

from agent_eval_harness.observability.otlp import events_to_otlp, _hex_hash


def test_ids_deterministic_and_distinct():
    events = [
        {"ts": 1.5, "kind": "step", "case_id": "c1", "payload": {}},
        {"ts": 1.5, "kind": "step", "case_id": "c2", "payload": {}},
        {"ts": 2.0, "kind": "step", "case_id": "c1", "payload": {}},
    ]
    doc = events_to_otlp(events, "run-d")
    spans = doc["resourceSpans"][0]["scopeSpans"][0]["spans"]
    assert len({s["spanId"] for s in spans}) == 3
    assert len({s["traceId"] for s in spans}) == 2  # c1 vs c2
    assert events_to_otlp(events, "run-d") == doc  # deterministic
    assert _hex_hash("a", "b") == _hex_hash("a", "b")
    assert _hex_hash("a", "b") != _hex_hash("b", "a")
