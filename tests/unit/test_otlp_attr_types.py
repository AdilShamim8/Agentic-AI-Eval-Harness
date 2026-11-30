"""OTLP: payload value types map to the right OTLP attribute value kinds."""

from agent_eval_harness.observability.otlp import events_to_otlp


def _attrs():
    events = [
        {
            "ts": 1.0,
            "kind": "e",
            "case_id": "c",
            "payload": {"b": True, "i": 7, "f": 0.5, "n": None, "s": "x"},
        }
    ]
    doc = events_to_otlp(events, "run-t")
    return {
        a["key"]: a["value"]
        for a in doc["resourceSpans"][0]["scopeSpans"][0]["spans"][0]["attributes"]
    }


def test_type_kinds():
    a = _attrs()
    assert a["payload.b"] == {"boolValue": True}
    assert a["payload.i"] == {"intValue": "7"}
    assert a["payload.f"] == {"doubleValue": 0.5}
    assert a["payload.s"] == {"stringValue": "x"}
    assert a["payload.n"] == {}
