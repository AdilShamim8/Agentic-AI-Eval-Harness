"""OTLP/HTTP JSON exporter (roadmap M7) — events out, spans to any collector.

The event schema was deliberately span-shaped from day one (``events.py``:
"name, ts, ids, payload — so an OTLP exporter can be added later without
schema changes"). This module is that exporter:

- One **trace per case** (traceId derived deterministically from
  sha256(run_id|case_id) — D-08's rule: environment-independent seeds, never
  ``hash()``), one **span per event** (spanId derived the same way), so the
  same run maps to the same trace topology on every export.
- Payloads pass through the same ``redact_payload`` boundary as JSONL export;
  secrets never reach the collector that did not already reach the report.
- Transport is OTLP/HTTP with **JSON encoding** (a first-class OTLP encoding)
  over stdlib ``urllib`` — no protobuf dependency, the zero-dependency
  install promise stays intact.
- Export failures NEVER raise into the caller: the exporter is operator
  tooling at the end of a run, so a down collector returns
  ``{"ok": False, "error": ...}`` and the run's artifacts are untouched.
  (The network sandbox guard from D13 applies to agent phases; this module
  runs post-run, and still catches ``SecurityViolation`` defensively.)

Spans are instant events (start == end): the harness records *decisions*,
not durations — durations belong to latency measurement (roadmap N4, live
backends), not to this exporter.
"""

from __future__ import annotations

import hashlib
import json
import urllib.error
import urllib.request
from typing import Any

from agent_eval_harness.security.redaction import redact_payload

OTLP_CONTENT_TYPE = "application/json"
DEFAULT_TIMEOUT = 5.0


def _hex_hash(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()


def _attr(key: str, value: Any) -> dict[str, Any]:
    """OTLP attribute: one typed value per key (strings only — the event
    schema is string-keyed; numbers are stringified on export, mirroring
    JSONL export semantics)."""
    if isinstance(value, bool):
        return {"key": key, "value": {"boolValue": value}}
    if isinstance(value, int):
        return {"key": key, "value": {"intValue": str(value)}}
    if isinstance(value, float):
        return {"key": key, "value": {"doubleValue": value}}
    if value is None:
        return {"key": key, "value": {}}
    return {"key": key, "value": {"stringValue": str(value)}}


def events_to_otlp(events: list[dict[str, Any]], run_id: str) -> dict[str, Any]:
    """Convert recorded event dicts into an OTLP/JSON `ExportTraceServiceRequest`.

    Deterministic by construction: identical event dicts map to identical
    span ids and trace ids (ids derive from the event *content*, never from
    salted state); span timing is the recorded ``ts`` field itself.
    """
    spans_by_case: dict[str, list[dict[str, Any]]] = {}
    for e in events:
        case_id = str(e.get("case_id") or "")
        kind = str(e.get("kind") or "event")
        try:
            ts = float(e.get("ts") or 0.0)
        except (TypeError, ValueError):
            ts = 0.0  # malformed timestamps degrade to epoch 0, never crash
        trace_id = _hex_hash(run_id, case_id)[:32]
        span_id = _hex_hash(run_id, case_id, kind, str(ts))[:16]
        raw_payload = e.get("payload") or {}
        clean_payload, _ = redact_payload(raw_payload)
        attributes = [
            _attr("case_id", case_id),
            _attr("phase", e.get("phase") or ""),
            _attr("run_id", run_id),
        ]
        if isinstance(clean_payload, dict):
            for key in sorted(clean_payload):
                attributes.append(_attr(f"payload.{key}", clean_payload[key]))
        elif clean_payload not in ("", [], (), None):
            attributes.append(_attr("payload", clean_payload))
        span = {
            "traceId": trace_id,
            "spanId": span_id,
            "name": kind,
            "kind": 1,  # INTERNAL
            "startTimeUnixNano": int(ts * 1_000_000_000),
            "endTimeUnixNano": int(ts * 1_000_000_000),
            "attributes": attributes,
            "status": {"code": 1},  # OK
        }
        spans_by_case.setdefault(case_id, []).append(span)
    spans = [s for case_id in sorted(spans_by_case) for s in spans_by_case[case_id]]
    return {
        "resourceSpans": [
            {
                "resource": {
                    "attributes": [
                        _attr("service.name", "agent-eval-harness"),
                        _attr("run_id", run_id),
                    ]
                },
                "scopeSpans": [
                    {
                        "scope": {"name": "agent_eval_harness.observability", "version": "1"},
                        "spans": spans,
                    }
                ],
            }
        ]
    }


class OtlpExporter:
    """POST converted events to an OTLP/HTTP endpoint; never raises."""

    def __init__(self, endpoint: str, timeout: float = DEFAULT_TIMEOUT):
        self.endpoint = endpoint
        self.timeout = timeout

    def export(self, events: list[dict[str, Any]], run_id: str) -> dict[str, Any]:
        """Returns {ok, spans, http_status, endpoint, error} — error only on failure."""
        payload = json.dumps(events_to_otlp(events, run_id)).encode("utf-8")
        request = urllib.request.Request(
            self.endpoint,
            data=payload,
            headers={"Content-Type": OTLP_CONTENT_TYPE},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as resp:
                status = getattr(resp, "status", None) or resp.getcode()
                return {
                    "ok": 200 <= int(status) < 300,
                    "spans": len(events),
                    "http_status": int(status),
                    "endpoint": self.endpoint,
                    "error": None,
                }
        except urllib.error.HTTPError as exc:
            return {
                "ok": False,
                "spans": len(events),
                "http_status": exc.code,
                "endpoint": self.endpoint,
                "error": f"HTTP {exc.code}: {exc.reason}",
            }
        except Exception as exc:  # network down, DNS, timeout, sandbox guard
            return {
                "ok": False,
                "spans": len(events),
                "http_status": None,
                "endpoint": self.endpoint,
                "error": f"{type(exc).__name__}: {exc}",
            }


def load_events_file(path: str) -> list[dict[str, Any]]:
    """Load redacted events from a run's ``.events.jsonl`` artifact."""
    events: list[dict[str, Any]] = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                events.append(json.loads(line))
    return events
