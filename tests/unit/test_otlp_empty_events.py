"""OTLP: zero events produce a valid, empty ExportTraceServiceRequest."""

from agent_eval_harness.observability.otlp import events_to_otlp


def test_empty_events():
    doc = events_to_otlp([], "run-none")
    spans = doc["resourceSpans"][0]["scopeSpans"][0]["spans"]
    assert spans == []
    assert doc["resourceSpans"][0]["resource"]["attributes"][0]["key"] == "service.name"
