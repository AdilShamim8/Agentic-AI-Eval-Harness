"""Schemas: dumps() emits parseable JSON for dataclass-like content."""

import json

from agent_eval_harness.core.schemas import dumps


def test_dumps_roundtrip():
    payload = {"z": 1, "a": [1, 2, 3], "nested": {"k": "v"}}
    text = dumps(payload)
    assert json.loads(text) == payload
