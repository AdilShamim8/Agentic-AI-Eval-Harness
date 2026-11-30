"""CLI: otlp --endpoint actually transports (faked transport, real flag path)."""

import json
import urllib.request

from agent_eval_harness.cli.app import main


class _Resp:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_endpoint_flag(monkeypatch, tmp_path, capsys):
    (tmp_path / "run-e.events.jsonl").write_text(
        '{"ts": 1.0, "kind": "step", "case_id": "c", "payload": {}}\n', encoding="utf-8"
    )
    seen = {}

    def _urlopen(req, timeout=None):
        seen["path"] = req.full_url
        seen["body"] = json.loads(req.data.decode("utf-8"))
        return _Resp()

    monkeypatch.setattr(urllib.request, "urlopen", _urlopen)
    rc = main(
        [
            "otlp",
            "run-e",
            "--runs",
            str(tmp_path),
            "--endpoint",
            "http://collector.internal:4318/v1/traces",
        ]
    )
    assert rc == 0
    assert seen["path"] == "http://collector.internal:4318/v1/traces"
    assert seen["body"]["resourceSpans"][0]["scopeSpans"][0]["spans"]
