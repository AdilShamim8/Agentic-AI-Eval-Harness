"""Dashboard: /api/runs lists a run whose record landed in runs_dir."""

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


def test_runs_listing(server, monkeypatch):
    url, tmp = server
    monkeypatch.setenv("AEH_RUNS_DIR", str(tmp / "runs"))
    from agent_eval_harness.cli.app import main

    assert main(["run", "--benchmark", "react_basic", "--limit", "2", "--json"]) == 0
    with urllib.request.urlopen(f"{url}/api/runs", timeout=10) as r:
        assert r.status == 200
        body = r.read().decode("utf-8")
    assert "react_basic" in body
