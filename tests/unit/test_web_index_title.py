"""Dashboard: the index page carries its title and viewport (a11y basics)."""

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


def test_index_basics(server):
    url, _ = server
    with urllib.request.urlopen(url, timeout=10) as r:
        html = r.read().decode("utf-8")
    assert "<title>Agent Eval Harness" in html
    assert 'name="viewport"' in html
