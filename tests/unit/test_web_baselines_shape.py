"""Dashboard: GET /api/baselines lists committed baselines with names."""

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


def _patch_baselines(tmp_path):
    import json

    b = tmp_path / "baselines" / "main.json"
    b.write_text(
        json.dumps(
            {
                "name": "main",
                "run_id": "r",
                "author": "a",
                "metrics": {"pass_rate": 0.9, "cases": 56},
            }
        ),
        encoding="utf-8",
    )


def test_baselines_list(server):
    url, tmp = server
    _patch_baselines(tmp)
    with urllib.request.urlopen(f"{url}/api/baselines", timeout=10) as r:
        assert r.status == 200
        assert "main" in r.read().decode("utf-8")
