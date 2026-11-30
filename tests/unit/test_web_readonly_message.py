"""Dashboard: read-only viewer refuses execution and SAYS WHY."""

import threading
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from agent_eval_harness.web.server import DashboardHandler


@pytest.fixture()
def server(tmp_path):
    (tmp_path / "runs").mkdir()
    (tmp_path / "baselines").mkdir()
    DashboardHandler.runs_dir = str(tmp_path / "runs")
    DashboardHandler.baselines_dir = str(tmp_path / "baselines")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), DashboardHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", tmp_path
    srv.shutdown()


def test_readonly_refusal_names_mode(server, monkeypatch):
    url, tmp = server
    import json as _json

    import urllib.error

    ro = tmp / "ro"
    ro.mkdir()
    record = ro / "run-x.json"
    record.write_text(_json.dumps({"run_id": "run-x"}), encoding="utf-8")
    # make runs_dir point at a non-writable location: a read-only mount stand-in
    DashboardHandler.runs_dir = str(ro)
    import os

    os.chmod(str(ro), 0o555)
    try:
        req = urllib.request.Request(
            f"{url}/api/run",
            data=b'{"benchmark": "react_basic", "limit": 2}',
            headers={"Content-Type": "application/json"},
        )
        with pytest.raises(urllib.error.HTTPError) as exc:
            urllib.request.urlopen(req, timeout=10)
        assert exc.value.code == 503
        assert "READ-ONLY" in exc.value.read().decode("utf-8")
    finally:
        os.chmod(str(ro), 0o755)
