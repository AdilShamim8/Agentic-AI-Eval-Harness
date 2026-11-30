"""OTLP exporter (roadmap M7) — tests.

Self-contained (INC-11's lesson): fake transport via monkeypatched
``urlopen`` for failure paths, plus ONE real loopback round-trip (a stdlib
HTTP receiver on 127.0.0.1 gets the actual POST — same pattern as the web
server tests) so the transport itself is verified, not just its doubles.
"""

from __future__ import annotations

import json
import threading
import urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer

from agent_eval_harness.observability.otlp import (
    OtlpExporter,
    events_to_otlp,
)


def _events() -> list[dict]:
    return [
        {
            "ts": 1700000000.5,
            "kind": "agent_step",
            "phase": "agent",
            "case_id": "case-1",
            "payload": {"tool": "search", "skill": 0.85, "attempts": 2},
        },
        {
            "ts": 1700000000.9,
            "kind": "tool_call",
            "phase": "agent",
            "case_id": "case-1",
            "payload": {"tool": "search"},
        },
        {
            "ts": 1700000001.2,
            "kind": "agent_step",
            "phase": "agent",
            "case_id": "case-2",
            "payload": {"api_key": "sk-abcdefghijklmnop"},
        },
    ]


def _spans(doc: dict) -> list[dict]:
    return doc["resourceSpans"][0]["scopeSpans"][0]["spans"]


def _attr_value(span: dict, key: str) -> object:
    for a in span["attributes"]:
        if a["key"] == key:
            return a["value"].get("stringValue") or a["value"].get("intValue")
    return None


def test_otlp_shape_and_span_mapping():
    doc = events_to_otlp(_events(), "run-x")
    assert len(_spans(doc)) == 3
    resource = doc["resourceSpans"][0]["resource"]["attributes"]
    assert ("service.name", "agent-eval-harness") == (
        resource[0]["key"],
        resource[0]["value"]["stringValue"],
    )
    spans = _spans(doc)
    case1 = [s for s in spans if _attr_value(s, "case_id") == "case-1"]
    assert {s["name"] for s in case1} == {"agent_step", "tool_call"}
    assert len({s["traceId"] for s in case1}) == 1  # one trace per case
    assert len({s["traceId"] for s in spans}) == 2  # two cases -> two traces
    assert len({s["spanId"] for s in spans}) == 3


def test_otlp_deterministic_ids():
    a = events_to_otlp(_events(), "run-x")
    b = events_to_otlp(_events(), "run-x")
    assert a == b


def test_otlp_payload_attributes_and_redaction():
    spans = _spans(events_to_otlp(_events(), "run-x"))
    step = next(s for s in spans if _attr_value(s, "case_id") == "case-1")
    assert _attr_value(step, "payload.tool") == "search"
    assert _attr_value(step, "payload.attempts") == "2"  # int -> intValue->str
    leaked = next(s for s in spans if _attr_value(s, "case_id") == "case-2")
    value = _attr_value(leaked, "payload.api_key")
    assert value is not None and "sk-abcdefghijklmnop" not in str(value)
    assert "[REDACTED" in str(value)


def _fake_response(status: int = 200):
    class _Resp:
        def __init__(self, code):
            self.status = code

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    return _Resp(status)


def test_exporter_ok(monkeypatch):
    sent: dict = {}

    def _urlopen(req, timeout=None):
        sent["data"] = json.loads(req.data.decode("utf-8"))
        sent["headers"] = req.headers
        return _fake_response(200)

    monkeypatch.setattr("urllib.request.urlopen", _urlopen)
    result = OtlpExporter("http://collector:4318/v1/traces").export(_events(), "run-x")
    assert result["ok"] and result["http_status"] == 200 and result["spans"] == 3
    assert sent["headers"]["Content-type"] == "application/json"
    assert len(_spans(sent["data"])) == 3


def test_exporter_never_raises_on_failure(monkeypatch):
    def _raise(req, timeout=None):
        raise urllib.error.HTTPError(
            req.full_url,
            503,
            "collector down",
            {},
            None,  # type: ignore[arg-type]
        )

    monkeypatch.setattr("urllib.request.urlopen", _raise)
    result = OtlpExporter("http://collector:4318/v1/traces").export(_events(), "run-x")
    assert not result["ok"] and result["http_status"] == 503
    assert "collector down" in result["error"]

    def _explode(req, timeout=None):
        raise OSError("network unreachable")

    monkeypatch.setattr("urllib.request.urlopen", _explode)
    result = OtlpExporter("http://collector:4318/v1/traces").export(_events(), "run-x")
    assert not result["ok"] and result["http_status"] is None
    assert "OSError" in result["error"]


def test_cli_otlp_dry_run(tmp_path, capsys, monkeypatch):
    from agent_eval_harness.cli.app import main

    events_path = tmp_path / "run-y.events.jsonl"
    events_path.write_text("\n".join(json.dumps(e) for e in _events()) + "\n", encoding="utf-8")
    assert main(["otlp", "run-y", "--dry-run", "--runs", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    doc = json.loads(out[: out.rindex("}") + 1])
    assert len(_spans(doc)) == 3


def test_otlp_export_round_trip_to_real_receiver():
    """The transport itself, no doubles: a real stdlib HTTP receiver on the
    loopback gets the actual POST — correct path, content type, and a valid
    OTLP/JSON body with all three spans. (Loopback binding follows the web
    server tests' precedent; no agent-phase guard is installed in tests.)"""
    received: dict = {}

    class _Receiver(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0) or 0)
            received["body"] = self.rfile.read(length)
            received["content_type"] = self.headers.get("Content-Type")
            received["path"] = self.path
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"{}")

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), _Receiver)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        result = OtlpExporter(f"http://127.0.0.1:{server.server_address[1]}/v1/traces").export(
            _events(), "run-rt"
        )
    finally:
        server.shutdown()
    assert result["ok"] and result["http_status"] == 200 and result["spans"] == 3
    assert received["path"] == "/v1/traces"
    assert received["content_type"] == "application/json"
    doc = json.loads(received["body"])
    assert len(_spans(doc)) == 3
    assert all(0 <= s["startTimeUnixNano"] <= 2_000_000_000_000_000_000 for s in _spans(doc))


def test_otlp_converter_survives_malformed_events():
    """A corrupt events log must not crash the export: non-dict payloads,
    missing ts/kind/case_id fields, and non-string kinds all degrade to
    valid OTLP spans (the operator still gets their data out)."""
    events = [
        {"ts": 1700000000.1, "kind": "e", "case_id": "c1", "payload": ["a", "b"]},
        {"ts": 1700000000.2, "kind": "e", "case_id": "c2"},  # no payload key
        {"kind": "e"},  # no ts, no case_id
        {"ts": "not-a-number", "kind": 7, "case_id": "c3", "payload": {}},
        {"ts": 1700000000.3, "case_id": "c4", "payload": {"k": "v"}},  # no kind
    ]
    doc = events_to_otlp(events, "run-bad")
    spans = _spans(doc)
    assert len(spans) == 5
    assert {s["name"] for s in spans} == {
        "e",
        "event",
        "7",
    }  # missing kind -> "event"; non-string -> str()
    # the non-dict payload is carried as a single stringified attribute
    c1 = next(s for s in spans if _attr_value(s, "case_id") == "c1")
    assert _attr_value(c1, "payload") == "['a', 'b']"
    # missing ts degrades to epoch 0, never crashes
    no_ts = next(s for s in spans if not _attr_value(s, "case_id"))
    assert no_ts["startTimeUnixNano"] == 0


def test_cli_otlp_missing_events_file_exits_2(tmp_path, capsys, monkeypatch):
    from agent_eval_harness.cli.app import main

    assert main(["otlp", "no-such-run", "--dry-run", "--runs", str(tmp_path)]) == 2
    assert "events log not found" in capsys.readouterr().err
