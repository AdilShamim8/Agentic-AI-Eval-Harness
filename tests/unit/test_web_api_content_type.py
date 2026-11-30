"""Dashboard: every API endpoint speaks JSON; the index speaks HTML."""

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


def test_api_json_index_html(server):
    url, _ = server
    for path in ("/api/status", "/api/runs", "/api/benchmarks", "/api/baselines"):
        with urllib.request.urlopen(f"{url}{path}", timeout=10) as r:
            assert r.headers["Content-Type"].startswith("application/json"), path
    with urllib.request.urlopen(url, timeout=10) as r:
        assert r.headers["Content-Type"].startswith("text/html")
